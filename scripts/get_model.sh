#!/bin/sh
# Download the YAMNet sound model and its class names into models/.
set -e
cd "$(dirname "$0")/.."
mkdir -p models
curl -fsSL -o models/yamnet.tflite \
  https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/latest/yamnet.tflite
curl -fsSL -o models/yamnet_class_map.csv \
  https://raw.githubusercontent.com/tensorflow/models/master/research/audioset/yamnet/yamnet_class_map.csv
