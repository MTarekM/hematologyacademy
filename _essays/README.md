# Essay generation control

STOP: create a file named STOP in this folder to stop the essay generation loop.
The loop checks for it before every batch, finishes nothing half-written, writes manifest.json and exits.
Delete STOP to resume. The loop resumes from the first row in manifest.json with status untouched.
