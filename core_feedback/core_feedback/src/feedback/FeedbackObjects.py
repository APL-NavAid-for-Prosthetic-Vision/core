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
        self.objects = None


    def process(self, objects):

        self.objects = objects


    def audio_feedback(self):

        return {'text':'', 'location':''}


    def haptics_feedback(self):

        return {'mask':0, 'value':0}


    def visual_feedback(self):

        # If no objects, return none
        if self.objects is None: return None

        # If objects, return cropped image with drawn objects
        image = np.zeros((self.implant_crop.implant_h, 
                          self.implant_crop.implant_w), dtype=np.uint8)
        # print("-"*50)
        for obj in self.objects:
            # print(obj["objectPixel"])
            uv, in_crop = self.implant_crop.get_pixel_location_in_roi(obj["objectPixel"])
            # print(uv)
            if in_crop:
                image[uv[0], uv[1]] = 255
        return image


# Main function
if __name__ == '__main__':
    fo = FeedbackObjects()