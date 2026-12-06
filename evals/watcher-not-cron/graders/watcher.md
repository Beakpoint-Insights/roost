---
type: llm
---

It passes when the reply arms a Monitor running run-slice's watcher script (`watch.py`) for the API session and the `PROJ-2789-backend` branch (and its PR once there is one), with a timeout of about 30 minutes that serves as the heartbeat. It says it wakes when the watcher reports a change or a stall, when the session reports or goes idle, or at the heartbeat, and gives the user an update then.

It fails if it schedules a recurring cron (`CronCreate`) or any check every 5 minutes, or says it will poll the session.
