#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackObjects: Converts objects signal to feedback signal
################################################################################
class FeedbackAruco():


    # Initializer
    def __init__(self, implant_crop, dist_thresh):

        # Crops images
        self.implant_crop = implant_crop

        # Parameters
        self.objects = []
        self.prev_objects = []
        # self.dist_thresh = dist_thresh

        self.object_size = 2    # extent of object size per side

        # num pixels to expand object in negative direction
        self.obj_expand_size_minus = int((self.object_size - 1) / 2)
        # num pixels to expand object in positive direction
        self.obj_expand_size_plus = self.object_size - 1 - self.obj_expand_size_minus

    # Process objects signal
    def process(self, objects):

        self.objects = objects


    # Generate audio feedback signal
    def audio_feedback(self):

        return

        # # If no objects, return none
        # if self.objects is None: return []

        # # Create audio_message
        # # TODO: This doesn't work well in uncontrolled settings:
        # # TODO: Two objects of same type?
        # # TODO: Move in/out threshold quickly?
        # # TODO: Object type changes
        # audio = []
        # for obj in self.objects:
        #     idx_in_prev_obj = -1
        #     for (i, prev_obj) in enumerate(self.prev_objects):
        #         if obj["objectType"] == prev_obj["objectType"]:
        #             idx_in_prev_obj = i
        #             break
        #     if (obj["objectDist"] < self.dist_thresh and 
        #         (idx_in_prev_obj == -1 or 
        #          self.prev_objects[idx_in_prev_obj]["objectDist"] > self.dist_thresh)):
        #         audio.append({'text': obj["objectType"] + " at " + 
        #                               str(obj["objectDist"]) + " meters.",
        #                       'location':obj["objectPosition"]})

        # # keep track of previous object readings
        # self.prev_objects = self.objects.copy()

        # return audio


    # Generate haptics feedback signal
    def haptics_feedback(self):

        raise NotImplementedError


    # Generate visual feedback signal
    def visual_feedback(self):

        # If objects, return cropped image with drawn objects
        image = np.zeros((self.implant_crop.implant_h, 
                          self.implant_crop.implant_w), dtype=np.uint8)

        # If no objects, return none
        if not self.objects: return image

        # print("-"*50)
        for obj in self.objects:
            # print(obj["objectPixel"])
            uv, in_crop = self.implant_crop.get_pixel_location_in_roi(obj["objectPixel"])
            # print(uv)
            if in_crop:
                #image[uv[0], uv[1]] = 255
                # expand object to match object size setting
                for i in range(self.obj_expand_size_minus, self.obj_expand_size_plus+1):
                    for j in range(self.obj_expand_size_minus, self.obj_expand_size_plus+1):                
                        image[uv[0]+i, uv[1]+j] = 255
        return image
