# LimeGazer

**LimeGazer** (`fruity_webgazer`) integrates client-side [WebGazer.js](https://webgazer.cs.brown.edu/) webcam eye tracking into [LimeSurvey](https://www.limesurvey.org/) (versions 5.x and 6.x) as an installable Fruity child theme. All webcam frames are processed locally inside the participant's browser; only numeric `(x, y)` viewport coordinates and display dimensions are logged.

---

## Repository Contents

- `fruity_webgazer.zip`: Ready-to-upload LimeSurvey theme package (`config.xml`, `files/`, and `views/`).
- `config.xml`, `files/`, `views/`: Unpacked LimeSurvey Fruity child theme source files.
- [`calibration/readme.md`](calibration/readme.md): Nine-point screen calibration page template for LimeSurvey.
- [`Code-For-Embedded-Videos/Embedded.html`](Code-For-Embedded-Videos/Embedded.html): Self-hosted HTML5 `<video>` template with non-seeking playback enforcement and 10 Hz CSV gaze logging.
- [`firebase/readme.md`](firebase/readme.md): Vimeo player integration with 10 Hz CSV gaze upload to Firebase Storage.

---

## Installation

1. **Admin Access**: Log in to LimeSurvey with theme-upload permissions.
2. **Open Themes**: Navigate to **Configuration -> Themes** (Design Templates).
3. **Upload Theme Package**: Click **Upload & install** and select `fruity_webgazer.zip` from this repository.
4. **Activate for Survey**: Open your survey's **General settings** and select `fruity_webgazer` (**Fruity Theme**).

![Select Design](Images/select_desing.png)

Once activated, LimeSurvey publishes `files/webgazer.js` automatically through its asset manager, exposing `webgazer` and `window.initLimeGazer()` across survey question scripts.

---

## Usage

1. Edit a question in the question group where gaze tracking should start (typically after [9-point calibration](calibration/readme.md)).
2. Switch the question editor to **Source** mode:

![Open Source Code](Images/open_sourcecode.png)

3. Insert the listener script once per question group:

```html
<script>
  if (typeof webgazer !== 'undefined') {
    webgazer.setGazeListener(function(data, elapsedTime) {
      var webgazerVideoContainer = document.getElementById('webgazerVideoContainer');
      if (webgazerVideoContainer) {
        webgazerVideoContainer.style.display = 'none';
      }
      if (data == null) {
        return;
      }
      localStorage.setItem('GazePredictionX', String(data.x));
      localStorage.setItem('GazePredictionY', String(data.y));
    }).begin();
  }
</script>
```

Other scripts in the same survey read the latest viewport coordinates from `localStorage`:

```javascript
var retrievedGazeX = localStorage.getItem('GazePredictionX');
var retrievedGazeY = localStorage.getItem('GazePredictionY');
```

---

## CSV Gaze Upload

Numeric gaze logs (`video_timestamp;gazeX;gazeY;displayResX;displayResY`) can be uploaded to a self-hosted HTTP endpoint via `fetch()` or to Firebase Storage:

```javascript
var csvBlob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
var storageRef = firebase.storage().ref();
var fileRef = storageRef.child('Daytime/Path/' + filename);

fileRef.put(csvBlob)
  .then(function() {
    console.log('CSV file uploaded to Firebase Storage.');
  })
  .catch(function(error) {
    console.error('Error uploading CSV file:', error);
  });
```

---

## Fullscreen Enforcement

To pause stimulus playback automatically if a participant exits fullscreen mode:

```javascript
function isDocumentFullscreen() {
  return Boolean(
    document.fullscreenElement ||
    document.webkitFullscreenElement ||
    document.mozFullScreenElement ||
    document.msFullscreenElement
  );
}

function fullscreenChange() {
  if (!isDocumentFullscreen() && typeof player !== 'undefined') {
    player.pause();
  }
}

document.addEventListener('fullscreenchange', fullscreenChange);
document.addEventListener('webkitfullscreenchange', fullscreenChange);
document.addEventListener('mozfullscreenchange', fullscreenChange);
document.addEventListener('MSFullscreenChange', fullscreenChange);
```

---

## License

Released under the [MIT License](LICENSE). Bundles [WebGazer.js](https://webgazer.cs.brown.edu/) for client-side browser eye tracking.
