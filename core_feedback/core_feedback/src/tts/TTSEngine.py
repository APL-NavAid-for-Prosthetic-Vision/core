#!/usr/bin/env python

# Python Imports
from abc import ABC, abstractmethod

################################################################################
# TTSEngine
################################################################################
class TTSEngine(ABC):


    # Initializer
    def __init__(self):

        pass


    # Save Audio
    @abstractmethod
    def save(self, text):

        pass


    # Set Realtime Value
    @abstractmethod
    def speak(self, text, location):

        pass