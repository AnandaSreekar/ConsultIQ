import express from 'express';
import { z } from 'zod';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const app = express();
app.use(express.json({ limit: '1mb' }));
const frontendOrigin = process.env.FRONTEND_ORIGIN ?? 'http://localhost:5173';
app.use((req, res, next) => { res.header('Access-Control-Allow-Origin', frontendOrigin); res.header('Access-Control-Allow-Methods', 'GET,POST,OPTIONS'); res.header('Access-Control-Allow-Headers', 'Content-Type, X-Groq-Model'); if (req.method === 'OPTIONS') return res.sendStatus(204); next(); });
const knowledgeUrl = process.env.KNOWLEDGE_API_URL ?? 'http://localhost:8001';
const Email = z.object({ subject: z.string().min(1), body: z.string().min(1), sender: z.string().email().optional() });
type Review = { id: string; draftId: string; category: string; original: string; final: string; outcome: 'approved' | 'edited' | 'rejected'; deliverySucceeded: boolean; reason?: string; createdAt: string };
type DraftRecord = { category: string; risk: 'normal' | 'high'; body: string; createdAt: string };
type State = { reviews: Review[]; streaks: Record<string, { count: number; eligible: boolean }>; drafts: Record<string, DraftRecord>; sends: Record<string, { draftId: string; sentAt: string; simulated: true }> };
const stateFile = process.env.INBOX_STATE_FILE ?? path.join(process.cwd(), 'inbox-state.json');
fs.mkdirSync(path.dirname(stateFile), { recursive: true });
const loadState = (): State => { try { const state = JSON.parse(fs.readFileSync(stateFile, 'utf8')) as Partial<State>; return { reviews: state.reviews ?? [], streaks: state.streaks ?? {}, drafts: state.drafts ?? {}, sends: state.sends ?? {} }; } catch { return { reviews: [], streaks: {}, drafts: {}, sends: {} }; } };
const saveState = (state: State) => fs.writeFileSync(stateFile, JSON.stringify(state, null, 2), 'utf8');

app.get('/health', (_req, res) => res.json({ status: 'ok', service: 'inbox-agent', knowledge_api: knowledgeUrl }));
app.post('/draft', async (req, res) => {
  const parsed = Email.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({ error: 'invalid email', details: parsed.error.flatten() });
  const email = parsed.data;
  const risk = /refund|password|payment|security|legal/i.test(`${email.subject} ${email.body}`) ? 'high' : 'normal';
  try {
    const headers: Record<string, string> = { 'content-type': 'application/json' };
    if (typeof req.headers['x-groq-model'] === 'string') headers['x-groq-model'] = req.headers['x-groq-model'];
    const response = await fetch(`${knowledgeUrl}/query`, { method: 'POST', headers, body: JSON.stringify({ question: `${email.subject}\n${email.body}` }) });
    const evidence = await response.json() as { status: string; answer: string; evidence: unknown[] };
    const draft = evidence.status === 'answered' ? `Thanks for reaching out. ${evidence.answer}\n\nPlease let us know if you need help with the next step.` : 'Thanks for reaching out. A specialist will review this request and follow up.';
    const category = risk === 'high' ? 'sensitive' : 'product-support';
    const state = loadState();
    const intents = [/refund/i.test(email.body) ? 'refund' : '', /cancel/i.test(email.body) ? 'cancellation' : '', /quote|estimate|pricing/i.test(email.body) ? 'quotation' : '', /how|where|enable|configure/i.test(email.body) ? 'product-support' : ''].filter(Boolean);
    const draftId = crypto.createHash('sha256').update(`${email.subject}\n${email.body}`).digest('hex').slice(0, 20);
    state.drafts[draftId] = { category, risk, body: email.body, createdAt: new Date().toISOString() }; saveState(state);
    res.json({ draft_id: draftId, status: 'draft', category, intents: [...new Set(intents)], urgency: /urgent|immediately|asap/i.test(email.body) ? 'urgent' : 'normal', risk, draft, evidence: evidence.evidence ?? [], simulated_outbox: true, human_review_required: risk === 'high' || evidence.status !== 'answered', approval_streak: state.streaks[category] ?? { count: 0, eligible: false } });
  } catch { res.status(503).json({ error: 'knowledge service unavailable', retryable: true }); }
});
app.post('/feedback', (req, res) => {
  const input = z.object({ draft_id: z.string().min(1), category: z.string().min(1), original: z.string(), final: z.string(), outcome: z.enum(['approved', 'edited', 'rejected']), delivery_succeeded: z.boolean().default(false), reason: z.string().optional() }).safeParse(req.body);
  if (!input.success) return res.status(400).json({ error: 'invalid feedback' });
  const state = loadState(); const { draft_id: draftId, category, original, final, outcome, reason } = input.data; const current = state.streaks[category] ?? { count: 0, eligible: false };
  const draft = state.drafts[draftId];
  if (!draft || draft.category !== category) return res.status(404).json({ error: 'draft not found' });
  const duplicate = state.reviews.some(r => r.draftId === draftId);
  if (duplicate) return res.status(200).json({ stored: true, duplicate: true, approval_streak: current, autonomy_allowed: current.eligible && category !== 'sensitive' });
  state.reviews.push({ id: crypto.randomUUID(), draftId, category, original, final, outcome, deliverySucceeded: false, reason, createdAt: new Date().toISOString() }); saveState(state);
  res.status(201).json({ stored: true, delivery_recorded: false, approval_streak: current, autonomy_allowed: current.eligible && category !== 'sensitive' });
});
app.get('/streaks', (_req, res) => res.json(loadState().streaks));
app.get('/feedback', (_req, res) => res.json(loadState().reviews));
app.post('/send', (req, res) => {
  const input = z.object({ draft_id: z.string().min(1), idempotency_key: z.string().min(1), category: z.string().min(1), final: z.string().min(1), risk: z.enum(['normal', 'high']).default('normal') }).safeParse(req.body);
  if (!input.success) return res.status(400).json({ error: 'invalid send request' });
  const state = loadState(); const existing = state.sends[input.data.idempotency_key];
  if (existing) return res.json({ status: 'already_sent', ...existing });
  const draft = state.drafts[input.data.draft_id];
  if (!draft || draft.category !== input.data.category) return res.status(404).json({ error: 'draft not found' });
  if (draft.risk !== input.data.risk) return res.status(403).json({ error: 'draft risk mismatch' });
  const streak = state.streaks[input.data.category] ?? { count: 0, eligible: false };
  const review = state.reviews.find(item => item.draftId === input.data.draft_id);
  const humanApproved = review?.outcome === 'approved' && review.original === review.final;
  if (input.data.risk === 'high' || (!streak.eligible && !humanApproved)) return res.status(403).json({ error: 'human approval required', approval_streak: streak });
  const sent = { draftId: input.data.draft_id, sentAt: new Date().toISOString(), simulated: true as const }; state.sends[input.data.idempotency_key] = sent;
  if (humanApproved && review && !review.deliverySucceeded && input.data.risk === 'normal') {
    review.deliverySucceeded = true; streak.count += 1; streak.eligible = streak.count >= 20 && input.data.category !== 'sensitive'; state.streaks[input.data.category] = streak;
  }
  saveState(state);
  res.status(201).json({ status: 'sent', simulated_outbox: true, approval_streak: state.streaks[input.data.category] ?? streak, ...sent });
});
const port = Number(process.env.PORT ?? 8002);
app.listen(port, () => console.log(`Inbox Agent listening on ${port}`));
export default app;
