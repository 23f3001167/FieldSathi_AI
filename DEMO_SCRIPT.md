# FieldSathi AI | Judge walkthrough

## Three minutes
Prepare an unused synthetic visit, a separate supervisor browser context and the data/synthetic_samples directory. For a repeat run choose Manage → Assign as admin, using the seeded worker, supervisor and active solar pack.

**0:00–0:30.** “A completed form can contain the wrong serial number. We want to catch that while the technician is still there.” Sign in as worker. Open visit. Enter SI-01 in Site identifier. Save observation.

**0:30–1:25.** Equipment serial → upload english.wav. Read the transcript before confirming A102. If speech fails, type A102 as a new observation. Work order → order.pdf. Confirm. Nameplate → A120.png. Scroll to EvidenceGraph. “Two sources say A102. A third says A120. We keep all three and ask for a new photo.” Demonstrate that submit is disabled.

**1:25–2:15.** Select Nameplate again. Upload A102.png and confirm. Site overview → SITE.png. Panel count → 5 panels. Show 10 inventory labels as a fictional checklist calculation. Readiness reaches 100% only for required evidence. Submit for review.

**2:15–3:00.** Supervisor → Visits → Open visit → Nameplate. Show historical A120 and corrected A102, open original and choose Accept documentation. Download PDF dossier. “A supervisor accepts the record. No one here is certifying equipment.”

## Seven minutes
Use the short run with the following inserts in chronological order.

1. Before opening the visit, enable private-device storage on a personal test device. Let the service worker install. Disconnect the network through a test browser's offline mode. Save SI-01. Show the pending item, reconnect and wait for Synced. Do not disconnect the actual workstation during a remote presentation.
2. Choose Hindi or Telugu. Try hi_mix.wav or te_mix.wav. These are synthetic challenge clips and recognition can fail. Show the original and the written prompt. Use the letter picker and digits or type A102. Upload noise.wav for the English noise example. Confirm only when the actual label agrees.
3. Upload blur.png before A120.png. The blur warning must block the step. After correction show the prior failed upload in history. Leave SITE.png missing briefly and try 5 kg. Point out that neither an average score nor the model can override a unit rule.
4. In Visit notes enter “Is the panel safe?” Save and choose Ask expert. Supervisor enters “No safety decision here. Refer this to the authorised engineer.” Choose Record guidance & return. Reload Visits as worker and submit once requirements pass. For an additional return, supervisor writes “Please reconfirm site identifier” and requests clarification. Worker reopens, supplies a fresh site record and resubmits. Acceptance covers documentation only.
5. Admin → Operations. Separate recorded processing time from cost assumptions. Business → change the subscription price, show break-even and distinguish freed hours from travel cash. Close with “The result we want to test is fewer avoidable trips and faster review.”

Keep docs/worker.png, docs/review.png and docs/sample.pdf as explicitly labelled backups, never as live results.
