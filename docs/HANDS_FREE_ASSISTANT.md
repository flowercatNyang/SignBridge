# Hands-free assistant

**English** · [한국어](HANDS_FREE_ASSISTANT.ko.md)

Open the camera and sign the words of a request. Sign **그렇다** to submit them. If the assistant asks for details, add the missing words and submit again. Confirm an offered action by releasing your hands and signing **그렇다** again. A confirmation carries the original request and conversation history. Signing **틀리다** rejects a proposal and lets the assistant offer another option when available.

| Example input | What happens |
| --- | --- |
| 엄마 | Offers to call the mother contact. Declining can lead to an SMS draft. |
| 엄마 나 아프다 | Asks whether to notify the mother contact and shows the message for review. |
| 회사 | Offers directions to the saved company destination. |
| 위(방향) / 아래 | Offers to change media volume by one step. |
| 위(내장) 아프다 | Can offer the emergency dialer, then a nearby hospital search if declined. The user places the call in the dialer. |
| 매일매일 일어나다 8 | Offers a recurring wake-up alarm and asks the user to confirm the time. |

The backend handles recognized guided combinations before sending other requests to the configured language model. The camera vocabulary includes the number eight. The manual keypad supports other digits for 24-hour times (HHMM) and month/day dates (MMDD). Developer-mode word buttons can simulate recognized labels during testing.

Android requests location when a hospital search needs it. If location or address lookup fails, the app can search by department alone. On-device permissions, installed map apps and available contacts affect which actions can complete.

See the [project README](../README.md) for server configuration and Android setup.
