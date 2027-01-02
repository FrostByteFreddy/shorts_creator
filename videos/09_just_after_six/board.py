"""The storyboard shows the real flat pictures of scene.js"""
from pathlib import Path
from draw import from_scene
PICTURES = from_scene(Path(__file__).parent, {'*': .6, 'rush': .45, 'stairs': .6})
