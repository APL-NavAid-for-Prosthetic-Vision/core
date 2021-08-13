#!/usr/bin/env python

# Python Imports
from abc import ABC, abstractmethod
from typing import List, Tuple

################################################################################
# TTSEngine
################################################################################
class TTSEngine(ABC):


    # Initializer
    def __init__(self):

        pass


    @abstractmethod
    def save(self, text: str, filename: str):

        pass


    @abstractmethod
    def speak(self, text: str, location: list = [0, 0, 0]):

        pass


    @abstractmethod
    def convert(self, text: str) -> Tuple[List[int], int]:

        pass
