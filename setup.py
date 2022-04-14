#!/usr/bin/env python

from distutils.core import setup
from catkin_pkg.python_setup import generate_distutils_setup

setup_args = generate_distutils_setup(
     packages=['core','core.feedback','core.gui_core','core.landmarks','core.speech','core.tts','core.vr'],
     package_dir={'': 'src'}
)

setup(**setup_args)