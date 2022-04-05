#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackImage: Converts image signal to feedback signals
################################################################################
class FeedbackImage():


    # Initializer
    def __init__(self, implant_crop):

        # Crops images
        self.implant_crop = implant_crop

        # Image
        self.image = None


    # Processes goal signal
    def process(self, image):

        self.image = image


    # Generate audio feedback signal
    def audio_feedback(self):

        raise NotImplementedError


    # Generate haptics feedback signal
    def haptics_feedback(self):

        raise NotImplementedError


    # Generate visual feedback signal
    def visual_feedback(self):

        # If no objects, return none
        if self.image is None: 
            image = np.zeros((self.implant_crop.implant_h, 
                              self.implant_crop.implant_w), dtype=np.uint8)
            return image

        return self.image
