from SpeechRecognition import SpeechRecognition
from SpeechProcessing import SpeechProcessing


sr = SpeechRecognition()
sp = SpeechProcessing()

while True:

    query = sr.listen()
    result = sp.process(query)

    if result is not None:
        print(result)