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
        self.options = {"objects":  output_modalities,
                        "goal":     output_modalities,
                        "command":  output_modalities}

        # input modalities
        self.feedback_objects = FeedbackObjects(implant_crop, dist_thresh)
        self.feedback_goal = FeedbackGoal(implant_crop)
        self.feedback_command = FeedbackCommand(implant_crop)


    def process_objects(self, objects):

        self.feedback_objects.process(objects)


    def process_goal(self, goal):

        self.feedback_goal.process(goal)


    def process_command(self, command):

        self.feedback_command.process(command)


    def feedback(self):

        # audio
        audio_output = []
        if self.options["objects"]["audio"]:
            audio_output = audio_output + self.feedback_objects.audio_feedback()
        if self.options["goal"]["audio"]:
            audio_output = audio_output + self.feedback_goal.audio_feedback()
        if self.options["command"]["audio"]:
            audio_output = audio_output + self.feedback_command.audio_feedback()
        # print(audio_output)

        # haptics
        haptics_output = {'mask':0, 'value':0}
        if self.options["command"]["haptics"]:
            haptics_output = self.feedback_command.haptics_feedback()
        elif self.options["objects"]["haptics"]:
            haptics_output = self.feedback_objects.haptics_feedback()
        elif self.options["goal"]["haptics"]:
            haptics_output = self.feedback_goal.haptics_feedback()
        
        # visual
        visual_output = None
        if self.options["objects"]["visual"]:
            visual_output = self.feedback_objects.visual_feedback()
        elif self.options["goal"]["visual"]:
            visual_output = self.feedback_goal.visual_feedback()
        if self.options["command"]["visual"]:
            pass

        # output
        output = {"audio":audio_output, "haptics":haptics_output, 
                  "visual":visual_output}
        return output


# Main function
if __name__ == '__main__':
    uf = UserFeedback()