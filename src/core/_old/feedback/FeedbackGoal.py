#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackGoal: Converts goal signal to feedback signals
################################################################################
class FeedbackGoal():


    # Initializer
    def __init__(self, implant):

        # Crops images
        self.implant = implant


    # Processes goal signal
    def process(self, goal):

        pass


    # Generate audio feedback signal
    def audio_feedback(self):

        raise NotImplementedError


    # Generate haptic feedback signal
    def haptic_feedback(self):

        raise NotImplementedError


    # Generate visual feedback signal
    def visual_feedback(self):

        raise NotImplementedError
