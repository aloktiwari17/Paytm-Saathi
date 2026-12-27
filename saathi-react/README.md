# Saathi React review

This is an isolated design and interaction preview for approval before Flutter work. It works on a narrow phone screen and on a desktop, with English, Hindi, Marathi, Hinglish and two colour themes.

Open [the built app](dist/index.html) in a browser or run these commands from this directory with Node 22 or newer.

```sh
npm ci
npm start
```

The server binds to [localhost](http://127.0.0.1:4173) and rebuilds when source files change. Reload the browser after edits. Set PORT for a different local port. Run `npm run build` to create a standalone HTML file with bundled fonts, icons, scripts, styles and license notices.

## A walkthrough

- **Home** has daily earnings and expenses. Switch the range and point at the chart, touch it or use the arrow keys. The eye hides dashboard amounts. The profile opens theme settings and a confirmed reset for this preview’s data.
- **Loans** explains an example loan in four payments. Try the recall questions. In the planner, add ₹1,200 of other costs. The initial ₹700 cushion becomes a ₹500 shortfall. Review and save to update Home. The estimate adds planned earnings net of workday costs to the money set aside and subtracts other expenses, then the instalment. It never initiates a payment.
- **Insurance** has a sample claim with two fields filled. Complete the blanks, select the two sample documents, review and confirm. Simulate a request for more information, respond and simulate closure. Save a draft before leaving an unfinished form.
- **Fraud help** displays emergency actions first. The phone link and [national reporting portal](https://www.cybercrime.gov.in/) are real. Only use them for actual incidents. Guidance follows [RBI electronic banking advice](https://rbi.org.in/commonman/images/FAME202426022024.pdf#page=31). The message checker uses local warning patterns. It cannot verify senders or certify a message as safe. Create a sample report to explore escalation and accepting or reopening a response.
- **My cases** filters saved plans, drafts and tickets. The text receipt is a record of simulated transitions.
- **Ask Saathi** uses local topic matching and the current example records. It can open the relevant screen. No LLM, remote ticket, real policy, real document, payment or banking integration is enabled.

## Privacy and scope

Use fictional data only. The preview stores saved case fields and preferences unencrypted in this browser under `saathi.review.v1`. Reset from the profile menu. Chat messages and scanned message text are temporary. Voice is optional and user initiated. Voice availability, language and whether audio goes to a speech service depend on the browser and operating system. Use localhost for microphone access. No backend keys or paid speech services are configured.

The backend API map is in [Frontend_API.md](../docs/Frontend_API.md). Authentication, server-side extraction, revision checks, upload and acknowledgement flows remain separate from this approval demo.

## Components

The interface uses [shadcn/ui](https://ui.shadcn.com/docs/components/dialog) dialogs, [Arc UI](https://uiarc.dev/docs) switches, [BoardUI](https://www.boardui.com/r/counter.json) counters, [Componentry](https://componentry.dev/) for the active assistant orb, [Bencho](https://bencho.dev/blocks/magnet-select) selection motion, [React Bits](https://reactbits.dev/text-animations/count-up) animated amounts and [Anime.js](https://animejs.com/) for transitions and chart drawing. Registry components were adapted to local styles, accessibility and Indian number grouping. Keep the license notices bundled with the application.
