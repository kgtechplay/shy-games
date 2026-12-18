# Play Console answers – Shy Games

Suggested answers for the policy forms, based on what the app does today. Re-check them whenever a feature changes. These are not legal advice; have the target-audience and privacy answers reviewed before you publish.

## 1. Privacy policy

- URL: `https://<your-site>/privacy`
- Also available: `/child-policy`, `/terms`

## 2. Account deletion (App content → Data deletion)

Play requires a deletion path both inside the app and on the web.

- Web URL to enter: `https://<your-site>/delete-account`
- Data that is deleted: username, display name, email address, password hash, and sign-in sessions
- Data kept: none in the active database (delivered emails stay in recipients' inboxes)
- Admin accounts cannot be removed from the public page by design

The sign-in, sign-up, and hub screens all show a "Delete account" link, so the option is reachable from inside the app as well as on the web.

## 3. Data safety form

**Does your app collect or share any of the required user data types?** Yes
**Is all of the user data collected by your app encrypted in transit?** Yes (HTTPS)
**Do you provide a way for users to request that their data is deleted?** Yes (in-app link and web URL above)

| Data type | Collected | Shared | Purpose | Optional? |
| --- | --- | --- | --- | --- |
| Name (display name) | Yes | No | App functionality, Account management | No |
| User IDs (username) | Yes | No | App functionality, Account management | No |
| Email address | Yes | No | App functionality, Account management, Communications | No |
| Passwords (Authentication info) | Yes | No | Account management | No |
| Other in-app content (answers typed in games) | Yes | Yes, see note | App functionality | No |

Note on sharing: service providers that process data **on our behalf** (Supabase for the database, Render for hosting, Google Gmail for email, OpenAI for AI-written game content) are **not** counted as "sharing" in the Play form, provided they only process it for us. Game text sent to the AI model contains the topic or answer the player typed, never the email or password.

Data types to answer **No** to: precise or approximate location, contacts, photos or videos, audio, files, calendar, health and fitness, financial info, web browsing history, installed apps, device or other IDs, crash logs, diagnostics, advertising ID.

Security practices checkboxes:
- Data is encrypted in transit: yes
- You can request data deletion: yes
- Committed to follow the Play Families Policy: see section 5

## 4. Content rating (IARC questionnaire)

Category: **Reference, News, or Educational** (or Game → Trivia and quiz if you list it as a game).

| Question | Answer |
| --- | --- |
| Violence | No |
| Sexuality or nudity | No |
| Profanity or crude humour | No |
| Controlled substances (drugs, alcohol, tobacco) | No |
| Gambling or simulated gambling | No |
| User-generated content shared with other users | No (players do not see each other's content) |
| Users can interact or exchange information | No |
| Shares the user's location | No |
| Allows digital purchases | No |
| Unrestricted web access | No |

Expected rating: PEGI 3 / ESRB Everyone / IARC 3+. Games that use AI-written text are instructed to stay non-violent and non-sexual, but AI output is not guaranteed. If you add free-text chat or player-to-player features, redo this form.

## 5. Target audience and content

The app is designed for ages 12 to 16.

Play lets you tick age groups: 5 and under, 6–8, 9–12, 13–15, 16–17, 18 and over.

- **Recommended:** tick **13–15** and **16–17** only, and treat 12-year-olds as outside the stated audience. This avoids the Designed for Families programme and the strictest rules for under-13s.
- If you want to include 12-year-olds, tick **9–12** as well. Your app then has to meet the Play Families Policy, which includes no ads from non-certified networks (you have none), a child-appropriate sign-up, and a privacy policy that covers children.

Other answers:
- Appeals to children: No (it is aimed at teens)
- Contains ads: **No**
- App is a news app: No
- Government app: No
- Health app: No
- Financial features: No
- COVID-19 contact tracing: No

## 6. Children's privacy law reminders

- **United States (COPPA):** applies to under-13s. Keep the audience at 13 and over, or get verifiable parental consent for younger users.
- **EU and UK:** the age of digital consent is between 13 and 16 depending on the country. Under that age, parental consent may be required.
- **India (DPDP Act):** requires verifiable parental consent for anyone under 18. If you are publishing in India, the admin-approval step is a start but not a legal substitute for parental consent.

The admin approval flow and the parent contact on the privacy pages help, but they do not replace a legal review.

## 7. Other App content declarations

| Declaration | Answer |
| --- | --- |
| Ads | No |
| App access | Restricted. Provide a test account in "App access": for example an approved player username and password for reviewers (create one in the admin page; do not use an admin account) |
| Financial features | None |
| Health | None |
| Data safety | See section 3 |
| Photo and video permissions | Not used |
| Advertising ID | Not used (declare "No") |

## 8. Release checklist

1. Set `VITE_API_BASE_URL` to the live API and run `npm run build` then `npx cap sync android`.
2. Allow the app origin in the backend CORS settings (`https://localhost` for the Capacitor app).
3. In `frontend/android/app/build.gradle`, raise `versionCode` for every upload and update `versionName`.
4. Build a signed `.aab` in Android Studio (Build → Generate Signed Bundle). Keep the keystore and its password out of git.
5. Create a closed test first. New personal accounts must run a closed test with testers before production.
