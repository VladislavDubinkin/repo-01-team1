# Known failures on the frozen test set

19 of 240 part-A fee questions did not get a complete draft. Grouped by cause (first matching cause):

## An earlier correct answer read as a complaint about money: 9

- **T9814492** (Business): "Good day, This is my second message about this. I asked to change the bundle, was told "in the web office", there is no such button in the app. Can it be done from today and not from next month? Returns season is coming " → complaint flag: not requested
- **T2549884** (Trade): "I asked to change the bundle, was told "in the web office", there is no such button in the app. This is my second message about this. Will this month be recalculated?" → complaint flag: not requested
- **T1831245** (Trade): "Again: I asked to change the bundle, was told "in the web office", there is no such button in the app. I expect a normal answer, not a template." → complaint flag: not requested
- **T1360383** (Pro): "Hello! I asked to change the bundle, was told "in the web office", there is no such button in the app. I got a template last time. Will this month be recalculated? Can it be done from today and not from next month? We op" → complaint flag: not requested
- **T1305013** (Business): "Subject: RE: Request: changing the bundle Hello. I asked to change the bundle, was told "in the web office", there is no such button in the app. Will this month be recalculated? I am a freelancer with one employee. Thank" → complaint flag: not requested
- **T1655311** (Business): "Subject: RE: Request: changing the bundle Hello. I already wrote about it on 2 July. I asked to change the bundle, was told "in the web office", there is no such button in the app. Will this month be recalculated? Thank " → complaint flag: not requested
- … and 3 more: T7771649, T9198324, T4420708.

## Non-fee question in the same message not flagged: 6

- **T9407277** (Start): "Hi, Our payment orders since 18 July each carry a commission of $1. Under which tariff item? Where can I see how many payments are left this month? I did not know there was a limit on the number of payments. Also, The we" → non-fee question not flagged
- **T1722826** (Business): "Subject: RE: Request: my bundle Good afternoon. How was the bundle chosen for our company? We did not sign anything. This is my second message about this. I only found out from the statement. The director asks me and I h" → missing: which_bundle; non-fee question not flagged
- **T6017634** (Business): "This is my second message about this. I was told one number for the cash withdrawal fee and charged another, $42.64. Is it part of the bundle or separate? It is not much but it appeared out of nowhere. One more thing: ca" → non-fee question not flagged
- **T5409446** (Business): "Again: why was I charged $21 on 01.07? Third time I am writing. We are a small agency, five people. And a separate question - the accoutnant sees the account but can not create a payment. How many ties do I have to ask?" → non-fee question not flagged
- **T4159000** (Business): "I got your letter about bundles. Which one do I have? It does not say. wrote on 28.07, no real answer. I only found out from the statement. We have one cash desk and one terminal. While I am here: Need to add a second us" → non-fee question not flagged
- **T5094731** (Trade): "Again: This is my second message about this. so I pay $39 for the bundle AND $18 because I sold too little by card? One more thing: how to export the statement for the first half of the year for the accounting software. " → non-fee question not flagged

## Question not recognised (wording outside the patterns): 3

- **T6957007** (Business): "Subject: My bundle Hello. Why was our company put on the Business bundle? The director asks me and I have nothing to tell him. Please reply to this email. Office manager [phone removed]" → missing: which_bundle
- **T3841940** (Trade): "Good morning. Refund the $39, I never chose this tariff. Otherwise we will close the account. Thanks a lot." → missing: why_bundle
- **T8920944** (Pro): "Subject: Request: my bundle Hi, How was the bundle chosen for our company? We did not sign anything. In the app I can not find where it is written. Waiting for your reply." → missing: which_bundle

## A non-fee question was answered as a fee question: 1

- **T9011528** (Pro): "Subject: RE: Question about the new app Dear Krona Bank, Wrote on 14 August, no real answer. There is no such menu on my screen. where exactly do I see which bundle the company is on and what was charged? Can I switch ba" → second line: not needed; non-fee question not flagged

# Issues the scorer does not count

Found by reading drafts; these drafts can still be scored complete. They are fixed in the next version, not in 1.0, because changing the drafter would mean running the test set again.

- The "where to see your payments" sentence appears twice: 5 drafts (T9892709, T8222194, T9407277, T7256400, T2350913).
- A Start client is told that Start is the cheapest bundle and how to switch: 2 drafts (T7256400, T2348097).
- The Sources line names the tariff table though no tariff row is cited: 15 drafts (T8478422, T2225197, T6957007, T4316175, T8333662, T1722826, T2430466, T7371097, …).
- A turnover figure the client mentions is treated as a charge ("I could not match $2,100"): 1 draft (T9960731).
