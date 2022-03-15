#!/usr/bin/env python

# Python Imports
import numpy as np

# Custom Imports
from feedback import *


################################################################################
# UserFeedback
################################################################################
class UserFeedback:


    # Initializer
    def __init__(self, implant_crop, dist_thresh):

        # options
        self.output_modalities = {"audio": False, "haptics": False, "visual": False}
        self.options = {"objects":  self.output_modalities.copy(),
                        "goal":     self.output_modalities.copy(),
                        "path":  self.output_modalities.copy(),
                        "image":    self.output_modalities.copy()}

        # input modalities
        self.feedback_objects = FeedbackObjects(implant_crop, dist_thresh)
        self.feedback_goal = FeedbackGoal(implant_crop)
        self.feedback_path = FeedbackPath(implant_crop)
        self.feedback_image = FeedbackImage(implant_crop)


    def process_objects(self, objects):

        self.feedback_objects.process(objects)


    def process_goal(self, goal):

        self.feedback_goal.process(goal)


    def process_path(self, path):

        self.feedback_path.process(path)


    def process_image(self, image):

        self.feedback_image.process(image)


    def feedback_audio(self):

        audio_output = []
        if self.options["objects"]["audio"]:
            audio_output = audio_output + self.feedback_objects.audio_feedback()
            
        if self.options["goal"]["audio"]:
            pass # audio_output = audio_output + self.feedback_goal.audio_feedback()
        if self.options["path"]["audio"]:
            audio_output = audio_output + self.feedback_path.audio_feedback()
        if self.options["image"]["audio"]:
            pass
        
        return audio_output


    def feedback_haptics(self):

        haptics_output = {'mask':0, 'value':0}
        if self.options["path"]["haptics"]:
            pass # haptics_output = self.feedback_path.haptics_feedback()
        elif self.options["objects"]["haptics"]:
            pass # haptics_output = self.feedback_objects.haptics_feedback()
        elif self.options["goal"]["haptics"]:
            pass # haptics_output = self.feedback_goal.haptics_feedback()
        elif self.options["image"]["haptics"]:
            pass

        return haptics_output

    
    def feedback_visual(self):

        # visual
        visual_output = None
        if self.options["image"]["visual"]:
            visual_output = self.feedback_image.visual_feedback()
        elif self.options["objects"]["visual"]:
            
            visual_output = self.feedback_objects.visual_feedback()
        elif self.options["goal"]["visual"]:
            pass # visual_output = self.feedback_goal.visual_feedback()
        elif self.options["path"]["visual"]:
            pass # visual_outptut = self.feedback_path.visual_feedback()

        return visual_output