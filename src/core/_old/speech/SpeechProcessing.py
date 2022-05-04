#!/usr/bin/env python

################################################################################
# SpeechProcessing: Skill identification and tts correction
#
# process() takes a string argument and looks for phrase:  "set goal to landmark #"
# if found, it returns:  ("set_goal", #)
#
################################################################################
class SpeechProcessing:


    # Initializer
    def __init__(self):

        pass

    # Identify skills and process text accordingly
    def process(self, speech):

        # Set Goal Skill
        goal_script = 'set goal to landmark'
        idx = speech.rfind(goal_script) 
        if idx != -1:
            landmark_number_str = self.fixword(speech[idx+len(goal_script)+1:])
            try:
                if landmark_number_str.isnumeric():
                    landmark_number = int(landmark_number_str)
                else:
                    landmark_number = self.text2int(landmark_number_str)
                return ("set_goal", landmark_number)
            except:
                pass

        return None


    # add fixes for common tts errors here
    def fixword(self, text):
        if "for" in text:
            return "four"
        else:
            return text

    # convert from words to numbers
    def text2int(self, textnum, numwords={}):

        if not numwords:
            units = [
            "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
            "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
            "sixteen", "seventeen", "eighteen", "nineteen",
            ]

            tens = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

            scales = ["hundred", "thousand", "million", "billion", "trillion"]

            numwords["and"] = (1, 0)
            for idx, word in enumerate(units):    numwords[word] = (1, idx)
            for idx, word in enumerate(tens):     numwords[word] = (1, idx * 10)
            for idx, word in enumerate(scales):   numwords[word] = (10 ** (idx * 3 or 2), 0)

        current = result = 0
        for word in textnum.split():
            if word not in numwords:
                raise Exception("Illegal word: " + word)

            scale, increment = numwords[word]
            current = current * scale + increment
            if scale > 100:
                result += current
                current = 0

        return result + current


# Main function
if __name__ == '__main__':
    sp = SpeechProcessing()
