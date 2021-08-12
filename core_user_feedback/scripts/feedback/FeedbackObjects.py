#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackObjects
################################################################################
class FeedbackObjects():


    # Initializer
    def __init__(self, implant_crop):

        self.implant_crop = implant_crop


    def process(self, objects):

        pass


    def audio_feedback(self):

        return {'text':'', 'location':''}


    def haptics_feedback(self):

        return {'mask':0, 'value':0}


    def visual_feedback(self):

        return np.zeros((100, 100))


# Main function
if __name__ == '__main__':
    fo = FeedbackObjects()