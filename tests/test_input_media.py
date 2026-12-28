"""Tests for the InputMedia model helpers."""

import pytest

from varna.client import _contains_input_file, _to_jsonable
from varna.input_file import InputFile
from varna.models import (
    InputMedia,
    InputMediaAudio,
    InputMediaDocument,
    InputMediaLivePhoto,
    InputMediaPhoto,
    InputMediaVideo,
)


class TestInputMediaPhoto:
    def test_to_dict(self):
        media = InputMediaPhoto('file-id', caption='cap', has_spoiler=True)

        assert media.to_dict() == {
            'type': 'photo',
            'media': 'file-id',
            'caption': 'cap',
            'has_spoiler': True,
        }

    def test_empty_media_raises(self):
        with pytest.raises(ValueError, match='media must not be empty'):
            InputMediaPhoto('')


class TestInputMediaVideo:
    def test_to_dict(self):
        media = InputMediaVideo(
            'file-id',
            width=640,
            height=360,
            duration=10,
            supports_streaming=True,
        )

        assert media.to_dict() == {
            'type': 'video',
            'media': 'file-id',
            'width': 640,
            'height': 360,
            'duration': 10,
            'supports_streaming': True,
        }


class TestInputMediaAudio:
    def test_to_dict(self):
        media = InputMediaAudio(
            'file-id',
            duration=120,
            performer='A',
            title='T',
        )

        assert media.to_dict() == {
            'type': 'audio',
            'media': 'file-id',
            'duration': 120,
            'performer': 'A',
            'title': 'T',
        }


class TestInputMediaDocument:
    def test_to_dict(self):
        media = InputMediaDocument(
            'file-id',
            disable_content_type_detection=True,
        )

        assert media.to_dict() == {
            'type': 'document',
            'media': 'file-id',
            'disable_content_type_detection': True,
        }


class TestInputMediaLivePhoto:
    def test_to_dict(self):
        media = InputMediaLivePhoto('video-id', 'photo-id', has_spoiler=True)

        assert media.to_dict() == {
            'type': 'live_photo',
            'media': 'video-id',
            'photo': 'photo-id',
            'has_spoiler': True,
        }

    def test_empty_photo_raises(self):
        with pytest.raises(ValueError, match='photo must not be empty'):
            InputMediaLivePhoto('video-id', '')


class TestInputMediaFromDict:
    def test_photo(self):
        media = InputMedia.from_dict({'type': 'photo', 'media': 'f'})
        assert isinstance(media, InputMediaPhoto)

    def test_video(self):
        media = InputMedia.from_dict({'type': 'video', 'media': 'f'})
        assert isinstance(media, InputMediaVideo)

    def test_audio(self):
        media = InputMedia.from_dict({'type': 'audio', 'media': 'f'})
        assert isinstance(media, InputMediaAudio)

    def test_document(self):
        media = InputMedia.from_dict({'type': 'document', 'media': 'f'})
        assert isinstance(media, InputMediaDocument)

    def test_live_photo(self):
        media = InputMedia.from_dict(
            {'type': 'live_photo', 'media': 'v', 'photo': 'p'}
        )
        assert isinstance(media, InputMediaLivePhoto)

    def test_unknown_type_raises(self):
        with pytest.raises(ValueError, match='unsupported input media type'):
            InputMedia.from_dict({'type': 'sticker', 'media': 'f'})


class TestInputMediaSerialization:
    def test_to_jsonable(self):
        payload = _to_jsonable(
            [InputMediaPhoto('a'), InputMediaVideo('b', caption='c')]
        )

        assert payload == [
            {'type': 'photo', 'media': 'a'},
            {'type': 'video', 'media': 'b', 'caption': 'c'},
        ]

    def test_contains_input_file(self):
        assert (
            _contains_input_file(
                {'media': [InputMediaPhoto(InputFile(b'X', filename='x.jpg'))]}
            )
            is True
        )
        assert (
            _contains_input_file({'media': [InputMediaPhoto('file-id')]})
            is False
        )
