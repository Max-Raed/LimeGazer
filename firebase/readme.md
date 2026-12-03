# Firebase Integration for LimeGazer

This guide shows how to serialize numeric `(video_timestamp, gazeX, gazeY, displayResX, displayResY)` samples at 10 Hz during Vimeo playback and upload the resulting CSV file to Firebase Storage. Webcam video is processed locally in the browser and is never uploaded.

## Steps for Firebase Connection

1. **Configure Firebase Storage**: Create a Firebase project, enable Cloud Storage, and copy your web app configuration keys into `firebaseConfig`.
2. **Embed in LimeSurvey**: Paste the HTML and script template below into your video question's source editor and replace `{VC01.qid}`, `{VC01.sgqa}`, `{INST01.qid}`, `{INST01.sgqa}`, and `{VIDEO01.qid}` with your survey placeholders.

## Firebase Storage Script

```html
<script src="https://www.gstatic.com/firebasejs/7.7.0/firebase-app.js"></script>
<script src="https://www.gstatic.com/firebasejs/7.7.0/firebase-storage.js"></script>
<script src="https://player.vimeo.com/api/player.js"></script>

<iframe allowfullscreen="" frameborder="0" height="274" id="video" src="https://player.vimeo.com/video/XXXXXXXXX" width="640"></iframe>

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

<script>
  var firebaseConfig = {
    apiKey: 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX',
    authDomain: 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX',
    projectId: 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX',
    storageBucket: 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX',
    messagingSenderId: 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX',
    appId: 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX'
  };

  if (typeof firebase !== 'undefined' && (!firebase.apps || firebase.apps.length === 0)) {
    firebase.initializeApp(firebaseConfig);
  }

  var correctQid = '{VC01.qid}';
  var correctSgqa = '{VC01.sgqa}';
  var instrRead = '{INST01.sgqa}';
  var instrReadQid = '{INST01.qid}';
  var videoQid = '{VIDEO01.qid}';
  var videoContainer = '{VIDEO01.qid}';

  var iframe = document.getElementById('video') || document.querySelector('iframe');
  var player = new Vimeo.Player(iframe);
  var playing = false;
  var isFullscreen = false;
  var simulationTime = 0;
  var data = [];

  function reloadFrame() {
    var vidFrame = document.getElementById('video');
    if (vidFrame) {
      vidFrame.src = vidFrame.src;
    }
  }

  function initialize() {
    if (iframe) {
      iframe.removeAttribute('sandbox');
    }
    var submitBtn = document.getElementById('ls-button-submit');
    if (submitBtn) {
      submitBtn.style.display = 'none';
    }

    var targList = document.getElementsByClassName('question-container');
    for (var i = 1; i < targList.length; i++) {
      targList[i].style.display = 'none';
    }

    var instrYes = document.getElementById('javatbd' + instrRead + 'Y');
    if (instrYes) {
      instrYes.addEventListener('click', function() {
        var vidQ = document.getElementById('question' + videoContainer);
        if (vidQ) {
          vidQ.style.display = 'block';
        }
      });
    }

    var corrYes = document.getElementById('javatbd' + correctSgqa + 'Y');
    if (corrYes) {
      corrYes.addEventListener('click', function() {
        if (submitBtn) {
          submitBtn.style.display = 'inline-block';
        }
        var targList2 = document.getElementsByClassName('question-container');
        for (var j = 2; j < targList2.length; j++) {
          targList2[j].style.display = 'inline-block';
        }
      });
    }

    var corrNo = document.getElementById('javatbd' + correctSgqa + 'N');
    if (corrNo) {
      corrNo.addEventListener('click', function() {
        alert('Please reload the page.');
      });
    }
  }

  document.addEventListener('DOMContentLoaded', function() {
    initialize();
  });

  player.on('play', function() {
    playing = true;
    player.requestFullscreen().catch(function() {});
  });

  player.on('pause', function() {
    playing = false;
    if (iframe) {
      iframe.classList.remove('disablehover');
    }
    player.exitFullscreen().catch(function() {});
  });

  player.on('ended', function() {
    playing = false;
    clearInterval(sampleTimer);
    var correctEl = document.getElementById('question' + correctQid);
    if (correctEl) {
      correctEl.style.display = 'block';
    }
    var instrEl = document.getElementById('question' + instrReadQid);
    if (instrEl) {
      instrEl.style.display = 'none';
    }
    var vidEl = document.getElementById('question' + videoQid);
    if (vidEl) {
      vidEl.style.display = 'none';
    }

    var csv = convertToCSV(data);
    uploadCSV(csv, '{PROLIFICID.shown}_{GROUPNAME}.csv');
    player.exitFullscreen().catch(function() {});
  });

  var sampleTimer = setInterval(function() {
    if (!playing) {
      return;
    }
    Promise.all([
      player.getCurrentTime(),
      player.getCameraProps().catch(function() {
        return { yaw: 0, pitch: 0, roll: 0 };
      })
    ]).then(function(res) {
      simulationTime = res[0];
      var cameraProps = res[1] || { yaw: 0, pitch: 0, roll: 0 };
      var retrievedGazeX = localStorage.getItem('GazePredictionX') || 'null';
      var retrievedGazeY = localStorage.getItem('GazePredictionY') || 'null';
      data.push({
        simulationTime: simulationTime,
        cameraProps: {
          yaw: cameraProps.yaw || 0,
          pitch: cameraProps.pitch || 0,
          roll: cameraProps.roll || 0
        },
        retrievedGazeX: retrievedGazeX,
        retrievedGazeY: retrievedGazeY,
        displayResX: window.screen.width,
        displayResY: window.screen.height
      });
    }).catch(function() {});
  }, 100);

  function convertToCSV(rows) {
    var csvRows = [];
    var headers = ['video_timestamp', 'yaw', 'pitch', 'roll', 'gazeX', 'gazeY', 'displayResX', 'displayResY'];
    csvRows.push(headers.join(';'));
    for (var i = 0; i < rows.length; i++) {
      var row = rows[i];
      csvRows.push([
        row.simulationTime.toFixed(1),
        row.cameraProps.yaw,
        row.cameraProps.pitch,
        row.cameraProps.roll,
        row.retrievedGazeX,
        row.retrievedGazeY,
        row.displayResX,
        row.displayResY
      ].join(';'));
    }
    return csvRows.join('\n');
  }

  function uploadCSV(csv, filename) {
    var csvBlob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    var storageRef = firebase.storage().ref();
    var fileRef = storageRef.child('Daytime/Path/' + filename);
    fileRef.put(csvBlob)
      .then(function() {
        console.log('CSV gaze log uploaded to Firebase Storage.');
      })
      .catch(function(error) {
        console.error('Error uploading CSV gaze log:', error);
      });
  }

  function checkFullscreenState() {
    return Boolean(
      document.fullscreenElement ||
      document.webkitFullscreenElement ||
      document.mozFullScreenElement ||
      document.msFullscreenElement
    );
  }

  function fullscreenChange() {
    isFullscreen = checkFullscreenState();
    if (!isFullscreen) {
      player.pause().catch(function() {});
    }
  }

  document.addEventListener('webkitfullscreenchange', fullscreenChange);
  document.addEventListener('mozfullscreenchange', fullscreenChange);
  document.addEventListener('fullscreenchange', fullscreenChange);
  document.addEventListener('MSFullscreenChange', fullscreenChange);
</script>
```

## Storage Notes

- **2D and 360° Video Compatibility**: Standard 2D Vimeo videos do not expose spherical camera properties, so `getCameraProps()` falls back cleanly to `{ yaw: 0, pitch: 0, roll: 0 }` while preserving 10 Hz `(timestamp, gazeX, gazeY)` logging.
- **Security Rules**: Restrict Firebase Storage write rules to your expected path prefix and CSV content type (`text/csv`). See the [Firebase documentation](https://firebase.google.com/docs/storage) for configuration details.
