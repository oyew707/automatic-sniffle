# automatic-sniffle

## Overview

python -m app.utils.populate_music_catalog --data_dir "Music/DME⧸Pop" --audio-type flac

### Run python tests
- Export env variables
```bash
export $(xargs < .env)
```
- Use the following command to run unit tests for adding 
```bash
python -m unittest discover -s app/test -v -p "test_pop_script.py"
```
- Ensure docker is running
- Use the following command to run the integrations test with the database
```bash
python -m unittest discover -s app/test -v -p "test_db_repo.py"
```

### Disclaimer

**Disclaimer:** Please ensure that you only download or use non-copyright/royalty-free music. I am not responsible for any misuse of this tool or for any copyright infringement that may occur.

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
yt-dlp -f "bestaudio/best" \
       -x \
       --audio-format flac \
       --embed-thumbnail \
       --embed-metadata \
       --write-info-json \
       -o "%(playlist_title)s/%(playlist_index)s - %(title)s.%(ext)s" \
       "PLAYLIST_URL"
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
docker compose --file docker/compose.yaml --env-file .env up -d --build
```
2. Open http://localhost:5137. (This is the APP_PORT in the .env file)
3. Stop the stack before moving on:
```bash
docker compose --file docker/compose.yaml --env-file .env down
```