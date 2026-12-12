# API examples

```powershell
Invoke-RestMethod http://localhost:8001/query -Method Post -ContentType 'application/json' -Body '{"question":"How do I enable member search filters?"}'
Invoke-RestMethod http://localhost:8002/draft -Method Post -ContentType 'application/json' -Body '{"subject":"Search filters","body":"How do I enable member search filters?"}'
Invoke-RestMethod http://localhost:8003/analyze -Method Post -ContentType 'application/json' -Body '{"transcript":"Client needs search filters and a mobile experience."}'
```
