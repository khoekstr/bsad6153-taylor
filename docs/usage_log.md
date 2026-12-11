# Usage Log (Weeks 4–8)

Every time you use your own website for your real decision, add a row, using the same columns as
your baseline log plus two more. Time yourself again so you can compare with your baseline.

Across four reading or watching decisions in my [baseline log](baseline_log.md), my median decision time was 6 minutes. Across six reading decisions using the site, my median was 1 minute. That was 5 minutes faster at the median. The [business case](business_case.md#8-my-measured-verdict) shows which decisions I compared.

|Date|What I was deciding|What I used on the site (views / chatbot / agent)|Time (min)|Did it help? Why or why not?|What I wished I knew|Confidence (1–5)|
|-|-|-|-|-|-|-|
|11/25|what to read|Signed in, in Discover mode|10|It helped me find an article, but when i started to read it, it had nothing to do with AI. So was actually a complete waste of time, other than finding an error in the website.|There was a flaw in the AI logic.  On the first 500 pulls, the AI check relevance before pulling in articles.  I didn't realize that with the syncs it stopped doing that.  So any article added at the sync may not be useable, even though AI gave a useability rating!?! Apparently when there weren't 5 related articles, AI just fell back on letting anything in. :(|1|

**Notes on anything that went wrong, or that I didn't trust:**



|11/25|what to read|Signed in, in Discover mode|1|I just read the first article that seemed to be relevant and it was actually quite interesting, about AI cognitive offloading.|The website didn't have all the features I had asked for such as if i liked the article and why.|2|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust:**



|11/25|If it would save my notes|Signed in Discover, clicked read and added notes|2|Yes, it was able to use the website to save my notes, then I went to Supabase and verified my saved notes where in there. YAY.|Without all the features I couldn't rate the article or mark that i wanted to return to it.  But I was able to mark how much of it I had finished reading.  <br />Also, the public version of the website is pretty boring.  Really only useful when signed int.|3|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust: Functionality was very poor.  I had ChatGPT create the site locally and I made multiple changes over the next few days, pushing to main for an update to live on 11//27 (PR #11).**



|11/27|what to read|Signed in, explore, 5/5 this month|1|With the updated functionality, I found an interesting article, skimmed it. marked it partially read, marked as favorites.|It was a very long article, I think my database design supports using AI to estimate the reading time of an article.  I'll have to look into that and include it as a search option in a later functionality update.|4|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust:**



|11/29|what to read|Public Explore|1|Compared to baseline, it was helpful in finding and article, but as Joshua noted in is feedback the topics are too  wide. The public view needs a Category filter.|I wish I knew that the functionality changes I made to the sign in website did not apply to the public view.|1|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust:  AI didn't realize I wanted the explore and discover views to be the same on public view and my view with the only exception that the public view doesn't have access to my notes.  I will have to change that on the next PR #12.**



|12/3|what to read|Signed in Recent Publications, chat bot|1|Compared to baseline, yes was much easier.|Chatbot can give me recommendations to read, but doesn't know what I already read.|3|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust:**



|12/3|what to read|Signed in Recent Publications, chat bot|1|Compared to baseline, yes was much easier.|Chatbot can give me most cited scholarly citations, but most are from 2019-2023. I asked most cited in last 90 days and it couldn't answer.  The bot can't combine the two tools.|3|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust: I don't trust the chat bot.  The tools are too restrictive, it doesn't help with much that I can't get from the explore view more confidently. I do want to consider adding citations as a feature on the explore page.**



|12/5|Assess Articles|Signed in Admin, Assessment workflow|10|functionality did not exist in baseline, but I suppose i could have used a LLM to search the web for articles of interest and give me summaries... I did this at the beginning to narrow my interests for the initial 500 ingest. |In M4 I deviated from instructions to create two new roles for the app (one public and one private).  But then for M5 and M6 i followed the instructions to expand app\_reader.  A better design would have been created new roles for these as it would have been nice to keep app\_reader the read only of the entire database for quality checks.  Then have the app use specified roles with different granted permissions for different tasks. |4|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust: It's an LLM doing the assessment so it could change every time.  There is nothing that the AI did 'wrong' but I tweaked the workflow functionality substantially as I tested.  Also, it's a bit suspicious that everything new seems to be getting a rating of 4/5.  I don't fully trust the ratings.  Also, the current design is exactly what I envisioned.  I wanted the assessment to take into consideration my notes and my ratings and use that it improve it's ratings.  I realize that was probably a bit too ambitious for this.  The current design is using the ingest/search\_preferences.json to identify search interests for the syncs.  So to change what is pulled in, I would have to change that document.  And the assessments is using docs/questions.md and app/assessment\_agent.py for ratings.  Neither of those docs are automatically updated based on my interactions, notes or personal ratings.**  



|12/7||||||4|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust:** 





**Other things I wish I new:**



