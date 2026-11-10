# Hisaab — a voice ledger for daily wages

**Hisaab helps daily-wage and informal workers keep a clear personal record of work, partial payments, and wages still due.** When details are tracked from memory or on paper, it can be difficult to see what has been earned, what has been received, and what remains outstanding. Hisaab makes that record easier to create and review in Hindi, without requiring the worker to type every entry.

## How it works

A worker speaks a short Hindi update about work or a payment. Hisaab transcribes it and uses deterministic parsing to prepare structured ledger entries. If required details are missing, it asks a fixed follow-up question; a numeric keypad is available for an amount that is easier to type. The worker reviews the employer, date, work details, and rupee amounts. For an uncertain employer, Hisaab asks for a separate acknowledgement. It saves nothing until the worker explicitly confirms the complete draft. A rejected draft leaves the ledger unchanged.

After confirmation, Hisaab updates the employer ledger and displays earned, received, and remaining amounts. For example, ₹500 earned with ₹200 received leaves ₹300 due. The worker can review entries and download a Hindi monthly statement.

## Built for reviewable records

The frontend uses **React, TypeScript, and Vite**. A **Python and FastAPI** backend handles speech requests, parsing, confirmation stages, and ledger operations. **SQLite** stores profiles and confirmed records. **Gnani speech services** provide Hindi speech recognition and spoken read-back when live mode is enabled. Docker Compose runs the app locally; a mock practice mode supports rehearsals without provider calls. The interface is available in Hindi and English, while speech input and generated read-back are Hindi.

Hisaab is a personal tracking aid. It does not process payments, provide payroll services, or certify legal proof. Its purpose is to help workers review and retain a clearer record of the work and payments they report.
