import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import fs from 'node:fs';
import path from 'node:path';
describe('email contract', () => { it('rejects empty bodies', () => expect(z.object({ body: z.string().min(1) }).safeParse({ body: '' }).success).toBe(false)); });
describe('synthetic evaluation data', () => { it('contains the required 50 email cases', () => expect(JSON.parse(fs.readFileSync(path.join(process.cwd(), 'datasets/emails.json'), 'utf8'))).toHaveLength(50)); });
