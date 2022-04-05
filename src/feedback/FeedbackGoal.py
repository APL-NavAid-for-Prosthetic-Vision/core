#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackGoal: Converts goal signal to feedback signals
################################################################################
class FeedbackGoal():


    # Initializer
    def __init__(self, implant_crop):

        # Crops images
        self.implant_crop = implant_crop


    # Processes goal signal
    def process(self, goal):

        pass


    # Generate audio feedback signal
    def audio_feedback(self):

        raise NotImplementedError


    # Generate haptics feedback signal
    def haptics_feedback(self):

        raise NotImplementedError


    # Generate visual feedback signal
    def visual_feedback(self):

        raise NotImplementedError
