# Milestone 4 peer review

Joshua Weaver’s [Kansas Hunt Weather PR #9](https://github.com/W3av3r82/bsad6153-weaver/pull/9) was reviewed on November 29, 2026. The AI inspected the PR diff, tests, and dated verification record. It did not run the deployed app or query Joshua’s database.

## AI comments and my verdicts as judge

| AI comment | Kara's verdict | AI Evidence | Kara's Comments
| --- | --- | --- | --- |
| The changed deployment configuration keeps the database credential out of source. | Valid | In `render.yaml`, `APP_DATABASE_URL` uses `sync: false`. The connection code reads the value from the environment. This check covers the PR diff. |Reviewed docs changed in this PR and confirmed no change to documents that protect secrets|
| The date and town controls use parameterized SQL. | Valid | In `app/read_model.py`, `load_board` passes the town list and selected date separately to `conn.execute` for both daily and hourly records. |Verified %s in the app/read_model.py, ensures placeholders in the query language to enable the user to select what to query|
| The application has read-only safeguards. Deployment permissions still need verification. | Valid | Both loaders check `current_user` before querying weather data, the connection requests read-only transactions, and the app issues SELECTs. The deployment write-denial check is still listed as pending in the verification record. |The app uses the read only app_reader permissions allowing SELECT queries but not DELETE queries. I checked the website and there's no place that would allow a user to make changes. |
| The three documented values match for one hour. An aggregate still deserves a separate check. | Unimportant | For Marquette at 8 a.m. CST on Nov 29, both columns in the verification record show 36.6°F, 21.3 mph and 333°. A comparison of one rainfall sum and its count of contributing hours would test the summary calculation. |The weather update is time stamped, so the most recent weather would portray the updated rainfall amounts|
| Connection failures produce a safe visitor message. | Valid | The loaders replace unexpected database exceptions with a fixed message. The page catches that error. The test injects simulated private server details and checks that the message omits them. |The app has a message when the weather can't be updated. |
| The town-switch test can pass even if the hourly table displays the first town after switching to the second. | Valid | The mock always returns both places, the page uses the first returned place, and the test only asserts which town was requested. Give the two towns distinct temperatures, return the requested town from the mock, and assert the displayed value after switching. This is a test gap. The real query filters by town. | App functionality works... selecting the town changes the query results. It would be helpful to have the Town Name in the results table or just above it to reinforce to the user what town they are seeing data for.|

## Kara’s Additional Observations

The app view options are good for the comparison. I wander why the detailed view only allows view of one town at a time? I noticed on the detailed view you can go back to previous dates and the information changes for some dates.  I wander if it would be helpful to grey out dates that don't have information... or is it even useful to view previous dates?  I noticed when I went back to look at Nov 23, I got data, but also still the banner that says freshness is older than 12 hours which is a bit confusing for looking at a previous date. 

## Joshua’s review of Kara’s app

Joshua confirmed parameterized SQL, safe error messages, and the four-day freshness warning. He asked for broader topic groups in Explore and Worth reading next. When I was updating my own site for functionality, I had included the AI generated higher-level category as a filter option in the explore view along side the Topic selector. The change was included in PR #11.  However, after reviewing Joshua's feedback I went back and noted I didn't see the option.  Turns out, when I had AI make the change, it only made the change on my signed-in account, not the public view.  I appreciate the feedback as it identified this gap.  I will make another change to ensure the public view is as I intended. 


[Joshua’s review on Kara’s PR #8](https://github.com/khoekstr/bsad6153-taylor/pull/8)
