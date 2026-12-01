# Outbound drafts

Three texts, ready to paste, for three different rooms. Nothing here has been sent. Posting is a decision for the holder, and nothing in these texts claims an endorsement, a certification, or a result we cannot show.

Rule that governs all three: **state what the thing does, what it refuses to do, and where it is wrong**. No comparative claim about other products, because we have not tested them against ourselves and a comparison without a test is marketing.

---

## A. Announcement inside the repository (GitHub Discussion)

> **The bench can be tried by anyone now, and it answers without us**
>
> `probe.py` is a deterministic matcher (no model, no key). Open an issue with one sentence in the body and a workflow replies within about a minute with one of four shapes: the gap card your sentence lands on, the command that pulls a subject's full history, what a person needs from you, or - if the body is empty - what to put there.
>
> It cannot approve anything, create a record, or close an issue; the reply prints its own bounds. Evidence, one issue per shape: #4 #5 #6 #10.
>
> What is still missing is stated on [STATUS.md](STATUS.md): no holder key yet, no independent witness, three external stamps still pending. If you find a sentence that lands on the wrong card, that is the most useful bug report we can get.

## B. Direct message to a peer (email or private message)

> Subject: A review bench that answers on its own - would you try one sentence?
>
> I have a small open repository whose only job is to say, honestly, which questions about an assurance case it cannot answer. A stranger can test it in about three minutes: open one issue, write one sentence in the body, and a workflow replies with the named gap it lands on, or with a statement that it matched nothing and a person has to look.
>
> There is no model involved and no key: it is a table match, so you can rerun it yourself with `python probe.py --text "<your sentence>" --out out/x` (writes `out/x/reply.md`; without `--out` it only prints the state). It does not grade work, does not create records, and cannot close anything.
>
> What I am not claiming: that this is better than anything else, that it is certified, or that any organisation endorses it. Two of nineteen gap cards are covered, nine are only analogous, eight are out of scope - that is on the page.
>
> If you have five minutes, the useful test is a sentence you think it *should* catch and probably will not. https://github.com/SynomosAI/open-review-bench/blob/main/TRY.md

## C. Short post (social, 120 words)

> A bench, not a body. Say one sentence about an assurance case in an issue; a deterministic matcher replies with which of 19 admitted gaps you landed on, or tells you a person has to look. No model, no key, rerun it yourself.
>
> It refuses to approve, to record, or to close. 2 cards covered, 9 analogous, 8 out of scope - published, because a number nobody can check is marketing.
>
> Try one sentence: [link]

---

## Where these must not go

| Room | Why not, for now |
|---|---|
| ITU / W3C / IETF mailing lists | a contribution needs a declared role and a named document; a repo announcement reads as self-promotion and would be answered as such |
| Any "we are compliant" framing | the desk admits 8 of 19 questions; a compliance claim is false on its own page |
| Groups where we have an unanswered thread | posting a second thread is the duplicate-posting mistake already made once (#618, FG-TIDA/themes#59) |

## Before anything is sent

1. the holder reads it and changes anything that sounds like a claim;
2. the link in it resolves, and the issue template it points at opens;
3. one person outside the project has read it and said what they understood - if they understood something we did not say, the text is wrong, not them.
