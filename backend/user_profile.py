"""Self-service profile details and bounded, verified photographs."""
from datetime import datetime
from io import BytesIO
import warnings
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.concurrency import run_in_threadpool

import auth
import database

router = APIRouter(prefix='/api/profile')
MAX_PHOTO_BYTES = 2 * 1024 * 1024
MAX_PHOTO_PIXELS = 16_000_000
FORMATS = {'image/jpeg': 'JPEG', 'image/png': 'PNG', 'image/webp': 'WEBP'}


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    display_name: str = Field(min_length=1, max_length=100)
    expected_updated_at: datetime

    @field_validator('display_name', mode='before')
    @classmethod
    def trim_name(cls, value):
        return value.strip() if isinstance(value, str) else value


def current_profile(connection, user_id):
    row = connection.execute(
        f'SELECT {auth.USER_COLUMNS} FROM auth_users WHERE id=%s', (user_id,)
    ).fetchone()
    if not row:
        raise HTTPException(404, 'Account not found.')
    photo = connection.execute(
        'SELECT version FROM auth_profile_photos WHERE user_id=%s', (user_id,)
    ).fetchone()
    return {**auth.public_user(row), 'photo_version': str(photo['version']) if photo else None}


@router.get('')
def get_profile():
    with database.connect() as connection:
        return current_profile(connection, auth.actor()['id'])


@router.put('')
def update_profile(payload: ProfileUpdate):
    user_id = auth.actor()['id']
    with database.connect() as connection:
        row = connection.execute(
            'UPDATE auth_users SET display_name=%s,updated_at=clock_timestamp() '
            'WHERE id=%s AND updated_at=%s RETURNING id',
            (payload.display_name, user_id, payload.expected_updated_at),
        ).fetchone()
        if not row:
            raise HTTPException(409, 'Your account changed. Refresh before updating your profile.')
        return current_profile(connection, user_id)


def validate_photo(data, content_type):
    if content_type not in FORMATS:
        raise HTTPException(422, 'Select a JPG, PNG or WebP image.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=[FORMATS[content_type]]) as source:
                if source.format != FORMATS[content_type] or source.width * source.height > MAX_PHOTO_PIXELS:
                    raise ValueError('Unsupported image dimensions or format')
                if getattr(source, 'n_frames', 1) != 1:
                    raise ValueError('Animated images are not supported')
                source.load()
                image = ImageOps.exif_transpose(source)
                # Re-encoding removes embedded metadata and trailing non-image content.
                image = image.convert('RGB' if content_type == 'image/jpeg' else 'RGBA')
                image.info.clear()
                output = BytesIO()
                image.save(output, format=FORMATS[content_type])
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise HTTPException(422, 'Select a valid JPG, PNG or WebP image.') from None
    result = output.getvalue()
    if len(result) > MAX_PHOTO_BYTES:
        raise HTTPException(422, 'The processed image must not exceed 2 MB.')
    return result


def save_photo(user_id, data, content_type):
    with database.connect() as connection:
        connection.execute(
            'INSERT INTO auth_profile_photos(user_id,image,content_type,version) VALUES (%s,%s,%s,%s) '
            'ON CONFLICT(user_id) DO UPDATE SET image=EXCLUDED.image,content_type=EXCLUDED.content_type,version=EXCLUDED.version',
            (user_id, data, content_type, uuid4()),
        )
        return current_profile(connection, user_id)


@router.put('/photo')
async def upload_photo(request: Request):
    content_type = request.headers.get('content-type', '').lower()
    if content_type not in FORMATS:
        raise HTTPException(422, 'Select a JPG, PNG or WebP image.')
    data = bytearray()
    async for chunk in request.stream():
        if len(chunk) > MAX_PHOTO_BYTES - len(data):
            raise HTTPException(413, 'The image must not exceed 2 MB.')
        data.extend(chunk)
    image = await run_in_threadpool(validate_photo, bytes(data), content_type)
    return await run_in_threadpool(save_photo, auth.actor()['id'], image, content_type)


@router.get('/photo')
def get_photo():
    with database.connect() as connection:
        row = connection.execute(
            'SELECT image,content_type FROM auth_profile_photos WHERE user_id=%s', (auth.actor()['id'],)
        ).fetchone()
    if not row:
        raise HTTPException(404, 'No profile photograph is saved.')
    return Response(content=bytes(row['image']), media_type=row['content_type'], headers={
        'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
        'Content-Security-Policy': "default-src 'none'",
    })


@router.delete('/photo')
def remove_photo():
    user_id = auth.actor()['id']
    with database.connect() as connection:
        connection.execute('DELETE FROM auth_profile_photos WHERE user_id=%s', (user_id,))
        return current_profile(connection, user_id)
