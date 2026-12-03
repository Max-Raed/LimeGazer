# Embedded HTML5 Video Integration

`Embedded.html` records client-side `WebGazer.js` viewport coordinates (`video_timestamp`, `gazeX`, `gazeY`, `displayResX`, `displayResY`) at 10 Hz during playback of a self-hosted LimeSurvey `<video>` element. All webcam frames stay inside the participant's browser, and only numeric `(x, y)` coordinates are serialized to CSV upon completion.

## Setup

1. Upload your stimulus `.mp4` file to your LimeSurvey survey resources and update the `src="/upload/surveys/<SURVEY_ID>/files/<VIDEO>.mp4"` attribute in `Embedded.html`.
2. Update the LimeSurvey playback-check question IDs (`question111683`, `javatbd...Y`, `javatbd...N`) to match your survey's SGQA codes.
3. Configure either Firebase Storage (`firebaseConfig`) or replace `uploadCSVToFirebase(csv)` with a `fetch('/your-endpoint', { method: 'POST', body: csv })` call to your self-hosted logging server.
