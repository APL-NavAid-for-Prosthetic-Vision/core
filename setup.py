#!/usr/bin/env python

from distutils.core import setup
from catkin_pkg.python_setup import generate_distutils_setup

setup_args = generate_distutils_setup(
     packages=['core','core.landmarks','core.tts','core.vr','gui_core','gui_core.groups','gui_core.tabs','gui_core.widgets'],
     package_dir={'': 'src'}
)

setup(**setup_args)