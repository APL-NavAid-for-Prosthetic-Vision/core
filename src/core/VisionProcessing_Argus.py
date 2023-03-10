#====================================================================
#    NOTE:  THE CODE IN THIS FILE IS BASED ON COPYRIGHT CODE FROM 
#           SECOND SIGHT MEDICAL PRODUCTS PROTECTED BY NON-DISCLOURE
#           AGREEMENT (NDA);
#           DO NOT DISTRIBUTE THIS CODE OUTSIDE JHU/APL
#====================================================================

import numpy as np
import cv2
import rospy

from core.StimImage import StimImage
from core.AppCfg import AppCfg

#
# Questions:
#  - what is typical value for invariant pixel count threshold?
#     -- what value should be used for sighted users?
#  - overflow error in contrast enhancement filter
#

class VisionProcessing_Argus:

    # Initializer
    def __init__(self, stimImg: StimImage):

        app_cfg = AppCfg()
        userinfo = app_cfg.get_user_cfg()
        self.stimImg = stimImg

        # check stimulation parameters
        if self.stimImg.stim_width != 10 or self.stimImg.stim_height != 6:
            rospy.logwarn(f"WARNING: configuring Argus II image pipeline for implant size {self.stimImg.stim_width}x{self.stimImg.stim_height} (rather than the Argus II implant size 10x6)")

        # Contrast Enhancement parameters
        self.contrastGain = userinfo['argus']['contrast_enhancement']['contrast_gain']
        self.invariantPixelCountThreshold = userinfo['argus']['contrast_enhancement']['invariant_pixel_count']

        # DoG parameters
        self.weightCenter = userinfo['argus']['DoG']['weight_center']
        self.weightSurround = userinfo['argus']['DoG']['weight_surround']


    def RunVisionPipeline(self, img):
        """
        Run the image pipeline for the Argus system on the input image.
        For final output, keep image in standard gray scale intensity [0,255] rather
        than converting the intensity to range [0,31].
        """

        # crop to implant ROI
        procImg = self.stimImg.crop_to_roi(img)

        # resize to 20x12
        # OpenCV takes dsize order (x,y) (cols,rows) which is opposite of numpy order (y,x) (rows,cols)
        procImg = cv2.resize(procImg, dsize=(self.stimImg.stim_width*2, self.stimImg.stim_height*2), interpolation=cv2.INTER_LINEAR)

        # convert to grayscale
        procImg = cv2.cvtColor(procImg, cv2.COLOR_RGB2GRAY)

        # contrast enhancement
        procImg = self.Argus_ContrastEnhancementFilter(procImg, self.contrastGain, self.invariantPixelCountThreshold)

        # difference of gaussian
        procImg = self.Argus_DoGFilter(procImg, self.weightCenter, self.weightSurround)

        # resize to the implant resolution (10x6)
        procImg = cv2.resize(procImg, dsize=(self.stimImg.stim_width, self.stimImg.stim_height), interpolation=cv2.INTER_NEAREST)

        return procImg


    def Argus_ContrastEnhancementFilter(self, img, contrastGain, invariantPixelCountThreshold):
        """
        NOTE:  THIS CODE IS BASED ON COPYRIGHT CODE FROM SECOND SIGHT MEDICAL PRODUCTS
            PROTECTED BY NDA; DO NOT DISTRIBUTE OUTSIDE JHU/APL

        Enhances the contrast by spreading the histogram around a threshold
            The contrast enhancement is the first video processing task performed by the
            VPU for Argus II implant. This algorithm enhances the contrast by spreading
            the histogram around certain threshold called the invariable pixel counted treshold

        Parameters
            img                             (20x12 np.array, dtype=uint8)
            contrastGain                    (float, valid range [2,10]) for min contrast set gain = 2, you can't turn it off
            invariantPixelCountThreshold    (int, valid range [1,240]) pixel count (ordered by brightness) at which to set the invariant brightness level
        """

        if contrastGain < 2 or contrastGain > 10:
            rospy.logerror(f'Argus_ContrastEnhancement: invalid gain value {contrastGain}, valid range [2,10], setting contrastGain to default value 2')
            contrastGain = 2.0

        if invariantPixelCountThreshold < 1 or invariantPixelCountThreshold > 240:
            rospy.logerror(f'Argus_ContrastEnhancement: invalid invariant pixel count threshold {invariantPixelCountThreshold}, valid range [1,240], setting invariantPixelCountThreshold to default value 128')
            invariantPixelCountThreshold = 128   

        # rows, cols = img.shape
        # if rows != 12 or cols != 20:
        #     rospy.logwarn(f"Argus_ContrastEnhancement: input image size is {cols}x{rows}, but filter is designed for 20x12 input")

        maxBrightness = 255
        avgBrightness = np.mean(img)

        # compute the invariant level
        # compute the brightness level at which the
        # invariantPixelCountThreshold is exceeded for a histogram of the image
        #
        #   NOTE: the invariantPixelCountThreshold is impacted by the size of the
        #         image which should be size 20 x 12
        #
        bins = np.arange(0,maxBrightness+2) # produces [0,...,maxBrightness+1]
        imgHist, binEdges = np.histogram(img, bins)
        numAccumulatedPixels = 0
        invariantLevel_D = 128      # default to mid-level
        for brightIdx in range(maxBrightness+1):
            numAccumulatedPixels = numAccumulatedPixels + imgHist[brightIdx]
            if numAccumulatedPixels > invariantPixelCountThreshold:
                invariantLevel_D = brightIdx
                break

        # Adjust the invariant level using the average of the frame
        # Set the maximum deviation to 150 if D<M and 100 otherwise
        # (to address glare issue)
        maxDeviation_R = 150
        maxDeviation_L = 100
        # Previously:  deviation = abs(invariantLevel_D - avgBrightness)/maxDeviation_R
        if invariantLevel_D < avgBrightness:
            deviation = (avgBrightness - invariantLevel_D)/maxDeviation_L
        else:
            deviation = (invariantLevel_D - avgBrightness)/maxDeviation_R
        if deviation > 1:
            deviation = 1

        # Compute the invariant level in function of the deviation
        invariantLevel_L = deviation * avgBrightness + (1-deviation) * invariantLevel_D
        
        # Spread the histogram 
        # Remap the brightess value for each pixel
        imgOut = (img.astype('int') - invariantLevel_L) * contrastGain + invariantLevel_L
        imgOut[imgOut < 0] = 0
        imgOut[imgOut > maxBrightness] = maxBrightness
        #
        # Previously: this approach has overflow error for negative numbers
        #             (when invariantLevel_L is less than any pixel in img)
        #             since img is type 'uint8'
        #
        # imgOut = (img - invariantLevel_L) * contrastGain + invariantLevel_L
        # # Clamp the image to the maximum brightness value
        # imgOut[imgOut > maxBrightness] = maxBrightness

        return imgOut.astype('uint8')


    def Argus_DoGFilter(self, img, weightCenter=8, weightSurround=-4, brightness=0):
        """
        NOTE:  BASED ON COPYRIGHT CODE FROM SECOND SIGHT MEDICAL PRODUCTS
            PROTECTED BY NDA; DO NOT DISTRIBUTE OUTSIDE JHU/APL

        Performs the difference of gaussian using the kernels of the Argus II VPU
            The difference of gaussian is performed right after the contrast
            enhancement in the video processing done by the Argus II VPU 

        Parameters
            img             (20x12 np.array, dtype=uint8)
            weightCenter    (float) the weight of the center Gaussian kernel (fixed spread of 0.7)
            weightSurround  (float) the weight of the surround Gaussian kernel (fixed spread of 2.1)
            brightness      (float) additive brightness applied to output image
        """
        maxBrightness = 255
        
        # Digital kernels defined in the VPU
        centerKernel = [0.00006, 0.00961, 0.20541, 0.56985, 0.20541, 0.00961, 0.00006]
        surroundKernel = [0.07543, 0.13299, 0.18685, 0.20932, 0.18685, 0.13299, 0.07543]

        # Perform difference of gaussian once ImgOut has been contrast enhanced.
        row_of_c1=np.zeros_like(img, dtype='float32')
        row_of_s1=np.zeros_like(img, dtype='float32')
        column_of_c2=np.zeros_like(img, dtype='float32')
        column_of_s2=np.zeros_like(img, dtype='float32')
        rows, cols = img.shape
        for i in range(rows):
            row_of_c1[i,:] = np.convolve(centerKernel, img[i,:], 'same')
            row_of_s1[i,:] = np.convolve(surroundKernel, img[i,:], 'same')
        for j in range(cols):
            column_of_c2[:,j] = np.convolve(centerKernel, row_of_c1[:,j], 'same')
        for k in range(cols):
            column_of_s2[:,k] = np.convolve(surroundKernel, row_of_s1[:,k], 'same')

        imgOut = column_of_c2 * weightCenter + column_of_s2 * weightSurround + brightness
        imgOut[imgOut < 0] = 0
        imgOut[imgOut > maxBrightness] = maxBrightness

        return imgOut.astype('uint8')
