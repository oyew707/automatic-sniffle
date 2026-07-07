# automatic-sniffle

## Overview


### Download Music/playlist from Youtube

1. Install FFMPeg (a multi media library to extract audio, convert thumbnails and embed metadata into music files)
```bash
brew install ffmpeg
```

2. Install the feature rich audio downloader
```bash
pip install yt-dlp mutagen
```

3. Download the audio from a youtube playlist
```bash
yt-dlp --no-download \
       -f "bestaudio/best" \
       -x \
       --audio-format flac \
       --embed-thumbnail \
       --embed-metadata \
       --write-info-json \
       -o "%(playlist_title)s/%(playlist_index)s - %(title)s.%(ext)s" \
       "PLAYLIST_URL"
```
Example
```
yt-dlp --no-download \
       -f "bestaudio/best" \
       -x \
       --audio-format flac \
       --embed-thumbnail \
       --embed-metadata \
       --write-info-json \
       -o "%(playlist_title)s/%(playlist_index)s - %(title)s.%(ext)s" \
       "https://music.youtube.com/playlist?list=PLFJtbon_cmo0"
```

### How to test locally
1. Activate python environemnt
```bash
[ ! -d "asvenv" ] && python3.12 -m venv asvenv;
source asvenv/bin/activate; 
```
2. Install dependencies
```bash
pip install --upgrade -r requirements.txt
```
3. Export env variables
```bash
export $(xargs < .env)
```
3. build the fastapi
```bash
fastapi dev --reload --entrypoint app.main:app
```

### How to launch with docker
1. Start up your application:
```bash
docker compose --file docker/compose.yaml --env-file .env up -d
```
2. Open http://localhost:8000. (This is the APP_PORT in the .env file)
3. Stop the stack before moving on:
```bash
docker compose --file docker/compose.yaml down
```