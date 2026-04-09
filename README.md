# Photostream

Send a random image from an immich album to a (unencrypted) matrix room.
HEIC images are converted to JPEG images before being sent.

## Environment variables

* `IMMICH_API_KEY`
* `IMMICH_BASE_URL`
* `IMMICH_ALBUM` (Note that the sent images will be removed from the album)
* `MATRIX_HOMESERVER`
* `MATRIX_ACCESS_TOKEN`
* `MATRIX_CLIENT_ID`
* `MATRIX_DEVICE_ID`
* `MATRIX_ROOM_ID` (Room to send the image to)
