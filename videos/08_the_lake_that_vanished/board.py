"""The storyboard shows the real flat pictures of scene.js"""
from pathlib import Path
from draw import from_scene
PICTURES = from_scene(Path(__file__).parent, {'sink': .45, 'bus': .8, 'gone': .5, 'take': .45, 'fall': .35, '*': .62})
