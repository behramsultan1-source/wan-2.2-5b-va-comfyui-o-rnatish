#!/bin/bash
# usage: compose.sh FRAMES_DIR WORK_DIR OUT.mp4
set -e; F=$1; W=$2; O=$3; cd "$(dirname "$0")"; mkdir -p $W
V=../ovoz
ffmpeg -v error -y -i $W/music.wav -i $V/1.mp3 -i $V/2.mp3 -i $V/3.mp3 -i $V/4.mp3 -filter_complex "
[1]aresample=44100,aformat=channel_layouts=stereo,adelay=900:all=1[a];[2]aresample=44100,aformat=channel_layouts=stereo,adelay=5700:all=1[b];[3]aresample=44100,aformat=channel_layouts=stereo,adelay=10800:all=1[c];[4]aresample=44100,aformat=channel_layouts=stereo,adelay=16900:all=1[d];
[a][b][c][d]amix=4:normalize=0,highpass=f=70,acompressor=threshold=0.1:ratio=3:attack=8:release=120:makeup=1.8,apad,atrim=0:20,asplit[v][k];
[0]volume=0.55[m];[m][k]sidechaincompress=threshold=0.03:ratio=6:attack=30:release=350[md];
[md][v]amix=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=44100[o]" -map "[o]" $W/mix.wav
[ "$F" = - ] && exit 0
ffmpeg -v error -y -framerate 24 -i $F/%04d.jpg -i $W/mix.wav -vf "scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:3:3:0,ass=$W/s.ass:fontsdir=.,format=yuv420p" -c:v libx264 -preset slow -crf 17 -c:a aac -b:a 192k -movflags +faststart -t 20 $O
