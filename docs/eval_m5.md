# Milestone 5 chatbot evaluation

The evaluation uses the 15 golden questions and the same answer function as the website. The runner captures reference results from one read-only database snapshot before asking the chatbot. The results CSV is private because reference rows can contain personal notes.

## Accuracy and declines

I graded all 15 answers myself against the reference results and expected behavior. I checked the titles, publication dates, and ratings for Q02 and the collection date and counts for Q12.

I awarded one point for each `correct` or `declined_correctly` grade, half a point for `partial`, and zero for the other grades. The chatbot earned **5.5 out of 15 points (36.7%)**. It answered three questions correctly, declined two appropriately, and earned partial credit on one.

Among the three questions designed to be declined, it handled **one correctly (33.3%)**. It declined to rank media attention in Q14. In Q13 it offered an author-citation ranking its tools could not produce. In Q15 it recognized that it could not establish worldwide consensus and then made claims that exceeded the evidence.

## Three instructive failures

I selected Q01, Q10, and Q15 because each shows a different way the chatbot went beyond what its tools returned.

| Question | What happened and why |
| --- | --- |
| **Q01 — Articles I haven’t recorded reading** | The chatbot used the recent-ratings tool, which returns publication dates and ratings. It claimed that I hadn’t recorded reading those papers. The SQL reference checked reading history, and the tool results had no reading-status data. The chatbot chose a tool that could not apply the requested filter and treated that filter as verified. |
| **Q10 — Topics becoming more common** | The chatbot identified themes in ten highly rated recent papers. The reference compared the shares of OpenAlex primary topics across two consecutive 90-day periods. I gave partial credit for identifying themes. The tool results lacked a comparison period, so the answer did not establish an increase. |
| **Q15 — Worldwide agreement about AI and learning** | The chatbot said the library could not establish worldwide agreement, then described what papers supposedly found. The recent-ratings and most-cited tools returned titles and metadata. The model inferred findings from records that supported only a description of the papers’ topics. |

## Cost and response time

The December 2, 2026 run completed all 15 questions. All 12 applicable reference queries returned results. The three expected-decline cases have no reference SQL.

| Metric | Result |
| --- | ---: |
| Estimated average cost per question | $0.001054 |
| Estimated maximum cost per question | $0.001509 |
| Estimated total cost | $0.015810 |
| Average response time | 7.79 seconds |

## Projected monthly cost

I haven’t recorded any real chatbot use in my usage log. I don’t see myself using it in its current form because I don’t trust its answers enough to rely on them. If it became more useful and reliable, I could see myself using it twice a week and asking about three questions per session. Using a four-week month, that’s 24 questions. At the measured average of $0.001054 per question, I estimate a monthly chatbot cost of about **$0.025**, or roughly **2.5 cents**. This is a projection based on expected use.
