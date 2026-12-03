# Calibration Setup for LimeGazer

Proper calibration aligns client-side `WebGazer.js` gaze predictions with screen coordinates before stimulus presentation. All webcam frames remain local inside the browser.

## Steps for Calibration Setup

1. **Create a Calibration Page**: Add a dedicated mandatory single-checkbox question at the start of your LimeSurvey survey.
2. **Insert the Calibration Code**: Open the question's HTML source view and paste the snippet below, updating `answer265399X8157X110721SQ001` to match your mandatory checkbox input ID.

## Calibration Script

```html
<p>To calibrate the eye tracker, click all nine red squares. Move the cursor to each square, look directly at the square, and click once so it turns green.</p>
<div id="calibration-area"></div>

<style type="text/css">
  #calibration-area {
    position: relative;
    width: 100%;
    height: 75vh;
    min-height: 420px;
    border: 1px solid #222;
    box-sizing: border-box;
  }
  .custom-checkbox {
    position: absolute;
    width: 22px;
    height: 22px;
    margin: 0;
    background-color: #d92b2b;
    appearance: none;
    -webkit-appearance: none;
    border: 1px solid #000;
    cursor: pointer;
  }
  .custom-checkbox:checked {
    background-color: #1f9d55;
  }
</style>

<script>
  if (typeof webgazer !== 'undefined') {
    webgazer.clearData();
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

<script>
  (function() {
    var area = document.getElementById('calibration-area') || document.querySelector('article');
    if (!area) {
      return;
    }

    function createCustomCheckbox(x, y) {
      var checkbox = document.createElement('input');
      checkbox.type = 'checkbox';
      checkbox.className = 'custom-checkbox';
      checkbox.style.left = Math.max(0, Math.round(x)) + 'px';
      checkbox.style.top = Math.max(0, Math.round(y)) + 'px';
      area.appendChild(checkbox);
    }

    var w = area.clientWidth || 800;
    var h = area.clientHeight || 500;
    var boxSize = 22;

    // Four corners
    createCustomCheckbox(0, 0);
    createCustomCheckbox(w - boxSize, 0);
    createCustomCheckbox(0, h - boxSize);
    createCustomCheckbox(w - boxSize, h - boxSize);

    // Midpoints of each edge
    createCustomCheckbox(w / 2 - boxSize / 2, 0);
    createCustomCheckbox(w / 2 - boxSize / 2, h - boxSize);
    createCustomCheckbox(0, h / 2 - boxSize / 2);
    createCustomCheckbox(w - boxSize, h / 2 - boxSize / 2);

    // Center point
    createCustomCheckbox(w / 2 - boxSize / 2, h / 2 - boxSize / 2);

    var checkTimer = setInterval(function() {
      var checkboxes = area.querySelectorAll('.custom-checkbox');
      var allChecked = checkboxes.length > 0;
      checkboxes.forEach(function(cb) {
        if (!cb.checked) {
          allChecked = false;
        }
      });

      var doneButton = document.getElementById('answer265399X8157X110721SQ001');
      if (doneButton) {
        doneButton.checked = allChecked;
      }
      if (allChecked) {
        clearInterval(checkTimer);
      }
    }, 100);
  })();
</script>
```

Calibration regression weights persist across survey pages inside the participant's browser via [localForage](https://localforage.github.io/localForage/).

![Calibration View](../Images/calibration.png)

For local debugging between test runs, clear `webgazerGlobalData` and `webgazerGlobalSettings` in browser storage (`DevTools -> Application -> IndexedDB`):

![Delete Stored Calibration Data](../Images/delete_data.png)

## How Calibration Works

- **Client-Side Regression**: `WebGazer.js` fits a ridge-regression mapping from eye features to viewport pixels using the nine calibration clicks without transmitting webcam images.
- **Cross-Question Access**: Subsequent survey pages read `GazePredictionX` and `GazePredictionY` from `localStorage`.
