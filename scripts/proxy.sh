#!/usr/bin/env bash
# Лёгкая прокси-копия 540p для быстрой работы: proxy.sh in.mp4 out.mp4
ffmpeg -y -i "$1" -vf "scale='if(gt(iw,ih),960,540)':-2" -c:v libx264 -preset veryfast -crf 28 -c:a aac -b:a 96k "$2"
