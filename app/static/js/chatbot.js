document.addEventListener("DOMContentLoaded", function() {
    const chatInput = document.getElementById("chatInput");
    const chatMessages = document.getElementById("chatMessages");

    const startButton = document.getElementById("startRecording");
    const stopButton = document.getElementById("stopRecording");
    const voiceStatus = document.getElementById("voiceStatus");

    const suggestionButtons = document.querySelectorAll(".ai-suggestion");

    let mediaRecorder = null;
    let audioChunks = [];
    let microphoneStream = null;

    if (chatMessages) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Suggested questions.
    suggestionButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            if (chatInput) {
                chatInput.value = button.dataset.question || "";
                chatInput.focus();
            }
        });
    });

    // Ctrl + Enter submits the text question.
    if (chatInput) {
        chatInput.addEventListener("keydown", function(event) {
            if (
                event.key === "Enter" &&
                (event.ctrlKey || event.metaKey)
            ) {
                event.preventDefault();

                const form = chatInput.closest("form");

                if (form && chatInput.value.trim()) {
                    form.requestSubmit();
                }
            }
        });
    }

    // Voice input.
    if (startButton && stopButton && voiceStatus) {
        startButton.addEventListener("click", async function() {
            try {
                if (!navigator.mediaDevices ||
                    !navigator.mediaDevices.getUserMedia ||
                    !window.MediaRecorder) {
                    throw new Error(
                        "Voice recording is not supported by this browser."
                    );
                }

                microphoneStream =
                    await navigator.mediaDevices.getUserMedia({
                        audio: true
                    });

                audioChunks = [];

                let mimeType = "";

                if (MediaRecorder.isTypeSupported("audio/webm")) {
                    mimeType = "audio/webm";
                } else if (MediaRecorder.isTypeSupported("audio/ogg")) {
                    mimeType = "audio/ogg";
                } else if (MediaRecorder.isTypeSupported("audio/mp4")) {
                    mimeType = "audio/mp4";
                }

                mediaRecorder = mimeType ?
                    new MediaRecorder(microphoneStream, { mimeType }) :
                    new MediaRecorder(microphoneStream);

                mediaRecorder.addEventListener("dataavailable", function(event) {
                    if (event.data && event.data.size > 0) {
                        audioChunks.push(event.data);
                    }
                });

                mediaRecorder.addEventListener("stop", async function() {
                    const recordingType =
                        mediaRecorder.mimeType || "audio/webm";

                    const audioBlob = new Blob(audioChunks, {
                        type: recordingType
                    });

                    microphoneStream.getTracks().forEach(function(track) {
                        track.stop();
                    });

                    microphoneStream = null;

                    await transcribeRecording(audioBlob);
                });

                mediaRecorder.start();

                startButton.disabled = true;
                stopButton.disabled = false;

                voiceStatus.textContent =
                    "Recording... Speak clearly, then press Stop recording.";

            } catch (error) {
                voiceStatus.textContent =
                    error.message || "Could not start microphone.";
            }
        });

        stopButton.addEventListener("click", function() {
            if (mediaRecorder && mediaRecorder.state === "recording") {
                mediaRecorder.stop();
                stopButton.disabled = true;
                voiceStatus.textContent = "Processing your recording...";
            }
        });
    }

    async function transcribeRecording(audioBlob) {
        try {
            if (!audioBlob || audioBlob.size === 0) {
                throw new Error("The recording is empty.");
            }

            if (audioBlob.size > 10 * 1024 * 1024) {
                throw new Error("Recording is too large. Please record a shorter question.");
            }

            const formData = new FormData();
            const token = document.querySelector(
                'input[name="csrf_token"]'
            );

            if (token) {
                formData.append("csrf_token", token.value);
            }

            formData.append(
                "audio",
                audioBlob,
                "farmer-question.webm"
            );

            const response = await fetch(
                "/farmer/voice/transcribe", {
                    method: "POST",
                    body: formData,
                    credentials: "same-origin"
                }
            );

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.error || "Transcription failed."
                );
            }

            if (chatInput) {
                chatInput.value = result.transcript;
                chatInput.focus();
            }

            voiceStatus.textContent =
                "Your speech was converted to text. Review it and press Send.";

        } catch (error) {
            voiceStatus.textContent =
                error.message || "Could not transcribe the recording.";
        } finally {
            startButton.disabled = false;
            stopButton.disabled = true;

            if (microphoneStream) {
                microphoneStream.getTracks().forEach(function(track) {
                    track.stop();
                });
                microphoneStream = null;
            }
        }
    }

    // Spoken answers using the browser's available speech voices.
    document.querySelectorAll(".speak-answer").forEach(function(button) {
        button.addEventListener("click", function() {
            if (!("speechSynthesis" in window)) {
                alert("Spoken answers are not supported by this browser.");
                return;
            }

            const text = button.dataset.speak || "";

            if (!text.trim()) return;

            window.speechSynthesis.cancel();

            const utterance = new SpeechSynthesisUtterance(text);

            const language = document.documentElement.lang || "ur";

            const languageCodes = {
                ur: "ur-PK",
                en: "en-PK",
                pa: "pa-IN",
                ps: "ps-AF",
                sd: "sd-PK",
                skr: "ur-PK",
                bal: "ur-PK"
            };

            utterance.lang = languageCodes[language] || "ur-PK";
            utterance.rate = 0.9;

            window.speechSynthesis.speak(utterance);
        });
    });
});