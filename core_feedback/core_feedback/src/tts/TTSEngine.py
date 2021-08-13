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
    def save(self, text: str, filename: str):

        pass


    # Set Realtime Value
    @abstractmethod
    def speak(self, text: str, location: list = [0, 0, 0]):

        pass