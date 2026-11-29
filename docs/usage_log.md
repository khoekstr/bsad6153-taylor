# Usage Log (Weeks 4–8)

Every time you use your own website for your real decision, add a row, using the same columns as
your baseline log plus two more. Time yourself again so you can compare with your baseline.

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



|11/29|what to read|Public Explore|1|Compared to baseline, it was helpful in finding and article, but as Joshua noted in is feedback the topics are too  wide. The public view needs a Category filter.|I wish I knew that the functionality changes I made to the sign in website did not apply to the public view.  |1|
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust:  AI didn't realize I wanted the explore and discover views to be the same on public view and my view with the only exception that the public view doesn't have access to my notes.  I will have to change that on the next PR #12.** 



||what to read|Signed in Discover|||||
|-|-|-|-|-|-|-|

**Notes on anything that went wrong, or that I didn't trust:**

