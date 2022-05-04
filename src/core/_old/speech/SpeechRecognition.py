#!/usr/bin/env python

# Python Imports
import speech_recognition as sr


################################################################################
# SpeechRecognition
#
# The listen() function listens to mic and returns recognized text
#
################################################################################
class SpeechRecognition:


    # Initializer
    def __init__(self):

        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)  # we only need to calibrate once, before we start listening
            self.recognizer.pause_threshold = 1


    def listen(self):

        with self.microphone as source:
            print("Listening...")
            self.recognizer.pause_threshold = 1
            audio = self.recognizer.listen(source)

        try:
            print("Recognizing...")
            query = self.recognizer.recognize_google(audio, language ='en-in').lower()
            print(f"User said: {query}\n")
            return query
        except Exception as e:
            print("Unable to Recognize your voice.") 
            return ''


# Main function
if __name__ == '__main__':
    sr = SpeechRecognition()
    while True:
        query = sr.listen()
