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
        output_modalities = {"audio":False, "haptics":False, "visual": False}
        self.options = {"objects":  output_modalities.copy(),
                        "goal":     output_modalities.copy(),
                        "command":  output_modalities.copy(),
                        "image":    output_modalities.copy()}

        # input modalities
        self.feedback_objects = FeedbackObjects(implant_crop, dist_thresh)
        self.feedback_goal = FeedbackGoal(implant_crop)
        self.feedback_command = FeedbackCommand(implant_crop)
        self.feedback_image = FeedbackImage(implant_crop)


    def process_objects(self, objects):

        self.feedback_objects.process(objects)


    def process_goal(self, goal):

        self.feedback_goal.process(goal)


    def process_command(self, command):

        self.feedback_command.process(command)


    def process_image(self, image):

        self.feedback_image.process(image)


    def feedback_audio(self):

        audio_output = []
        if self.options["objects"]["audio"]:
            audio_output = audio_output + self.feedback_objects.audio_feedback()
        if self.options["goal"]["audio"]:
            pass # audio_output = audio_output + self.feedback_goal.audio_feedback()
        if self.options["command"]["audio"]:
            audio_output = audio_output + self.feedback_command.audio_feedback()
        if self.options["image"]["audio"]:
            pass

        return audio_output


    def feedback_haptics(self):

        haptics_output = {'mask':0, 'value':0}
        if self.options["command"]["haptics"]:
            pass # haptics_output = self.feedback_command.haptics_feedback()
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
        elif self.options["command"]["visual"]:
            pass # visual_outptut = self.feedback_command.visual_feedback()

        return visual_output