import asyncio
import os
import random
import aiofiles
import aiofiles.os
import magic
from pathlib import Path
from PIL import Image
from pillow_heif import register_heif_opener

register_heif_opener()


async def get_random_asset():
    from immichpy import AsyncClient

    async with AsyncClient(api_key=os.getenv("IMMICH_API_KEY"), base_url=os.getenv("IMMICH_BASE_URL")) as client:
        album_info = await client.albums.get_album_info(os.getenv("IMMICH_ALBUM"))
        print(f"Album Name: {album_info.album_name}, asset count: {album_info.asset_count}")
        asset_idx = random.randrange(0, album_info.asset_count)
        print(f"Randomly selected asset at index {asset_idx}: {album_info.assets[asset_idx]}")
        path = await client.assets.download_asset_to_file(album_info.assets[asset_idx].id, Path("./tmp"))
        print(f"Downloaded asset to {path}")

        return path, album_info.assets[asset_idx].id


async def remove_asset_from_album(asset):
    from immichpy import AsyncClient

    async with AsyncClient(api_key=os.getenv("IMMICH_API_KEY"), base_url=os.getenv("IMMICH_BASE_URL")) as client:
        print(await client.albums.remove_asset_from_album(os.getenv("IMMICH_ALBUM"), {'ids': [asset]}))


async def send_image(path: Path):
    from nio import AsyncClient, UploadResponse, RoomSendResponse

    client = AsyncClient(os.getenv("MATRIX_HOMESERVER"))
    client.access_token = os.getenv("MATRIX_ACCESS_TOKEN")
    client.user_id = os.getenv("MATRIX_CLIENT_ID")
    client.device_id = os.getenv("MATRIX_DEVICE_ID")

    mime_type = magic.from_file(path, mime=True)

    file_stat = await aiofiles.os.stat(path)
    async with aiofiles.open(path, "rb") as f:
        upload_response, _ = await client.upload(
            f,
            content_type=mime_type,
            filename=path.name,
            filesize=file_stat.st_size,
        )

    if not isinstance(upload_response, UploadResponse):
        raise Exception(f"Upload failed: {upload_response}")
    else:
        print(f"Uploaded image to the server: {upload_response.content_uri}")

    content = {
        "body": path.name,
        "url": upload_response.content_uri,
    }

    if mime_type.startswith("image/"):
        im = Image.open(path)
        (width, height) = im.size

        content['msgtype'] = "m.image"
        content['info'] = {
            "size": file_stat.st_size,
            "mimetype": mime_type,
            "thumbnail_info": None,
            "w": width,
            "h": height,
            "thumbnail_url": None,
        }
    else:
        content['msgtype'] = "m.file"
        content['info'] = {
            "mimetype": mime_type,
            "size": file_stat.st_size
        }

    send_response = await client.room_send(
        room_id=os.getenv("MATRIX_ROOM_ID"),
        message_type="m.room.message",
        content=content
    )

    if not isinstance(send_response, RoomSendResponse):
        raise Exception(f"Send failed: {send_response}")

    print("File sent")

    await client.close()


def heic_to_jpg(path: Path):
    if path.name[-5:].lower() != ".heic":
        return path

    print(f"Transcoding {path} to jpg")

    new_path = Path(path.parents[0], path.name.replace(path.name[-5:], ".jpg"))

    image = Image.open(path)
    image.convert('RGB').save(new_path)

    return new_path


async def main():
    path, id = await get_random_asset()
    path = heic_to_jpg(path)
    await send_image(path)
    await remove_asset_from_album(id)


if __name__ == "__main__":
    asyncio.run(main())
