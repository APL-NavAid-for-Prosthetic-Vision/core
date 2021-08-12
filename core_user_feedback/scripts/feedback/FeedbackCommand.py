#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackCommand
################################################################################
class FeedbackCommand():


    # Initializer
    def __init__(self, implant_crop):

        self.implant_crop = implant_crop


    def process(self, command):

        pass


    def audio_feedback(self, command):

        return 0


    def haptics_feedback(self, command):

        return 0


    def visual_feedback(self, command):

        return 0


# Main function
if __name__ == '__main__':
    fc = FeedbackCommand()