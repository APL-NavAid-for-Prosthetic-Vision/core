#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import yaml
import rospy
from image_geometry import PinholeCameraModel

from core.AppCfg import AppCfg
from core.StimROI import StimROI

################################################################################
# VisionProcessing: Converts input images to detected objects
################################################################################
class VisionProcessing:

    # Initializer
    def __init__(self, stimROI, semantic_seg_labels_file=None):

        # Get camera configuration
        app_cfg = AppCfg()
        self.caminfo = app_cfg.get_cam_cfg()        
        cam_model = PinholeCameraModel()
        cam_model.fromCameraInfo(self.caminfo)
        self.projMat = cam_model.projectionMatrix()

        self.stimROI = stimROI

        # Get semantic segmenation labels
        self.semanticLabels = None
        if semantic_seg_labels_file is not None:
            with open(semantic_seg_labels_file, 'r') as stream:
                try:
                    tmp = yaml.safe_load(stream)
                    self.semanticLabels = dict((v,k) for k,v in tmp['static'].items())
                except yaml.YAMLError as exc:                    
                    rospy.logerr(f"VisionProcessing: exception loading semantic labels file {semantic_seg_labels_file}")
                    print(exc)


    # Convert image to objects
    def find_obstacles(self, depthImg, semanticImg, maxDepth=5, 
        use_connected_components=False, depth_intensity_scaling=False):

        rospy.logerr("VisionProcessing::find_obstacles() - Implementation Deprecated")

        # TODO: crop to ROI first to save processing time

        # Clear ground pixels
        procDepthImg = self.clear_semantic_ground_pixels(depthImg, semanticImg)        
        # if (semanticImg is not None):
        #     procDepthImg = self.clear_semantic_ground_pixels(depthImg, semanticImg)
        # else:
        #     procDepthImg = depthImg.copy()

        # Depth thresholding to clear distant objects
        max_depth_value = maxDepth * 1000
        procDepthImg[procDepthImg > max_depth_value] = 0

        if use_connected_components:
            # Find Connected Components
            objects, cc_mask = self.compute_connected_objects(procDepthImg, semanticImg)
            
            # Highlight component locations
            image_out = np.zeros((self.stimROI.stim_height, self.stimROI.stim_width), dtype=np.uint8)
            for obj in objects:
                uv, in_roi = self.stimROI.get_stim_img_coordinate(obj["objectPixel"])
                if in_roi:

                    if depth_intensity_scaling:
                        intensity = (maxDepth - obj["objectDist"]) / maxDepth * 255
                        image_out[uv[1], uv[0]] = int(intensity)
                    else:
                        image_out[uv[1], uv[0]] = 255

            # # Draw objects on full image (instead of crop)            
            # elif self.output_type == "objects_full":
            #     image_out = np.zeros((self.stimROI.stim_height, self.stimROI.stim_width), dtype=np.uint8)
            #     for obj in objects:
            #         image_out[obj["objectPixel"][0]-10:obj["objectPixel"][0]+10, obj["objectPixel"][1]-10:obj["objectPixel"][1]+10] = 255            
            #return image_out, objects
        
        else:
            if depth_intensity_scaling:
                zero_idx = np.where(procDepthImg > 0)
                image_out = (((max_depth_value - procDepthImg) / max_depth_value) * 255).astype(np.uint8)
                image_out[zero_idx] = 0
            else:
                image_out = np.zeros_like(procDepthImg, dtype=np.uint8)
                image_out[(procDepthImg > 0)] = 255

            # crop to ROI region
            image_out = self.stimROI.crop_to_roi(image_out)
            # downsample to the implant resolution
            image_out = cv2.resize(image_out, (self.stimROI.stim_width, self.stimROI.stim_height))

        return image_out


    def clear_semantic_ground_pixels(self, image, semanticImg):
        """
        Set ground pixels in image to zero, using the semantic image to find the ground pixels

        Params:
            image        (numpy array) any single-channel image
            semanticImg  (numpy array: uint16?) semantic image labels of same dimension as image
        """

        # Find labels associated with ground
        ground_labels = [4,7,10,14,27,29,95]     
        #ground_labels = [semanticMap[1][i] for i, x in enumerate(semanticMap[0]) if x == "ground"]

        # Create ground mask
        #  1. reshape ground labels by adding a new final dimension of size 1 so we have
        #     an array of one-element arrays
        #  2. flatten semantic image to a single dimension
        #  3. now np.where() returns the image indexes that match each label index
        #     rather than returning a 2d image index matching a single value
        label_idx, img_idx_flattened = np.where(np.array(ground_labels)[:, None] == semanticImg.ravel())
        # Convert flattened image indexes back to the natural image index
        ground_idx = np.unravel_index(img_idx_flattened, semanticImg.shape)

        # debug
        ground_mask = np.zeros_like(semanticImg, dtype=np.uint8)
        ground_mask[ground_idx] = 255
        cv2.imshow("ground_mask", ground_mask)
        cv2.waitKey(1)

        # clear ground pixels
        image_out = image.copy()
        image_out[ground_idx] = 0
        return image_out


    # TODO: add optional ability to filter out small connected objects
    def compute_connected_objects(self, depthImg, semanticImg=None, kernel_size=20):
        """
        Find connected objects
        1. Create binary depth mask from non-zero depth values
        2. Apply morphology close / open to fill holes in the binary mask
        3. Find connected components
        4. Return the morphology mask and connected components

        Params:
            depthImg     (numpy array: uint16) depth image in units of millimeters
            semanticImg  (numpy array: uint16?) semantic image labels
            kernel_size  (pixels) kernel size of morphology operations
        """
        
        # Depth Mask from Thresholding
        depth_mask = np.zeros_like(depthImg, dtype=np.uint8)
        depth_mask[(depthImg > 0)] = 255

        # Morphological Operations
        k = np.ones((kernel_size,kernel_size), np.uint8)
        depth_mask = cv2.morphologyEx(depth_mask, cv2.MORPH_CLOSE, k)
        depth_mask = cv2.morphologyEx(depth_mask, cv2.MORPH_OPEN, k)

        # Connected Components
        num_labels, cc_img = cv2.connectedComponents(depth_mask)

        # Object Positions & Distances
        objects = []
        for label in range(1, num_labels):

            # object idx
            # we want to use the depth mask rather than processed mask for the object
            # indexes because we are computing the average depth from these indexes
            # and don't want to involve out-of-range depth values
            idx = np.where((cc_img == label) & (depth_mask != 0))

            # object pixel
            mean_x = int(np.mean(idx[0]))
            mean_y = int(np.mean(idx[1]))
            pixel = np.array([mean_x, mean_y])

            # object distance
            dist = np.min(depthImg[idx])/1000.0

            # object position
            ray = self.projectPixelTo3dRay(pixel, self.projMat)
            position = ray*dist            

            # object area
            area = len(idx[0])

            # object type
            if (semanticImg is not None) and (self.semanticLabels is not None):
                unique = np.unique(semanticImg[idx], return_counts=True)
                typeId = unique[0][np.argmax(unique[1])]
                if typeId == 0:
                    obj_type = "unknown"
                else:
                    obj_type = self.semanticLabels[typeId]
            else:
                obj_type = "unknown"

            # add object
            objects.append({"objectPixel":pixel, "objectDist":dist, 
                            "objectPosition":position, "objectArea":area, "objectType":obj_type})

        return objects, depth_mask


    def projectPixelTo3dRay(self, uv_rect, P: PinholeCameraModel.projectionMatrix):
        """
        Deproject a pixel to its corresponding 3d ray where the Z-value is 1
        such that multplying the ray vector by a depth value provides the 3D
        position of the point at that depth.
        
        Note: the return vector is not normalized
              (i.e., its Z value is 1, but the vector norm may be not equal to 1)
        
        Param
           uv_rect   pixel position [x,y] as list
           P         PinholeCameraModel (consolidated projection and intrinsic parameter 3x4 matrix)
        """
        # fx = P[0,0]
        # fy = P[1,1]
        # cx = P[0,2]
        # cy = P[1,2]
        #return np.array([(uv_rect[0] - cx) / fx, (uv_rect[1] - cy) / fy, 1.0])
        return np.array([(uv_rect[0] - P[0,2]) / P[0,0], (uv_rect[1] - P[1,2]) / P[1,1], 1.0]).reshape((3,1))


    def projectDepthTo3D(self, depth_img, P: PinholeCameraModel.projectionMatrix, pixel_offsets=(0,0)):
        """
        Deproject a depth image to its corresponding 3d pixel positions and return
        a 3-channel image of the (x,y,z) point locations

        Params
            depth_img       depth image
            P               camera projection matrix
            pixel_offsets   the (row,col) offset of the first pixel of depth_img (will be non-zero when depth_img is a crop from the full depth image)
        """
        rows, cols = depth_img.shape
        row_offset, col_offset = pixel_offsets

        # non-zero elements of the projection matrix
        fx = P[0,0]
        fy = P[1,1]
        cx = P[0,2]
        cy = P[1,2]

        # deproject depth image
        # compute the x- and y-components of the depth-normalized rays 
        # (rays with depth = 1) for each x and y position
        x_range = np.arange(col_offset, col_offset + cols, dtype=np.float32)
        y_range = np.arange(row_offset, row_offset + rows, dtype=np.float32)
        x_comp_vec = (x_range - cx) / fx   # row vector
        y_comp_vec = ((y_range - cy) / fy).reshape(rows, 1) # reshape to col vector
        # compute the x and y point positions by multiplying the depth-normalized
        # components by the actual depth at each pixel
        z_grid = depth_img / 1000.0
        x_grid = z_grid * x_comp_vec
        y_grid = z_grid * y_comp_vec

        # return image of 3D point positions
        return np.array([x_grid, y_grid, z_grid])


    def project3dToPixel(self, xyz, P: PinholeCameraModel.projectionMatrix):
        """
        Project a 3d position to its corresponding pixel

        Param
            xyz     3D point [x,y,z] in camera coordinates
            P       PinholeCameraModel (consolidated projection and intrinsic parameter 3x4 matrix)

        Returns     (u,v) coordinate of pixel (ordered as x,y not row,col)
        """
        fx = P[0,0]
        fy = P[1,1]
        cx = P[0,2]
        cy = P[1,2]
        return [fx*xyz[0]/xyz[2] + cx, fy*xyz[1]/xyz[2] + cy]   # u,v

    
    def downsample_image(self, img, height, width, interp="max_value", dtype=None):
        """
        Downsample with custom interpolation methods

            img     (numpy array) input image to downsample
            height  (int) downsample height
            width   (int) downsample width
            interp  (string) interpolation method options:
                        "max_value"
            dtype   (numpy.dtype) data type of downsampled image (default: img.dtype)
        """

        if img.shape[0] < height or img.shape[1] < width:
            rospy.logerr("downsample size is larger than input image, returning without downsampling")
            return None

        if dtype is None:
            dtype = img.dtype

        if interp == "max_value":
            #
            #  Interpolation Method: set each downsampled pixel to the max value 
            #                        from within the pixel region
            #
            img_out = np.zeros((height, width), dtype)
            rows, cols = img.shape
            row_inc = int(rows / height)
            col_inc = int(cols / width)
            for row in range(0,rows):
                # compute downsample row
                i = int(min(row / row_inc, height-1))
                for col in range(0,cols):
                    if img[row, col] > 0:
                        # compute downsample column
                        j = int(min(col / col_inc, width-1))
                        if img[row,col] > img_out[i,j]:
                            # set downsample pixel
                            img_out[i,j] = img[row,col]
            return img_out   


    def clear_depth_ground_ceiling_pixels(self, depth_img, gnd_height, ceil_height, T_map2cam, pixel_offsets=(0,0)):
        """
        Pixels in the depth image corresponding to ground or cieling are removed (intensity is set to zero)
        
        Params
            depth_img       full-res depth image, image is modified
            gnd_height      ground height with respect to the map frame
            ceil_height     ceiling height with respect to the map frame
            T_map2cam       homogeneous form matrix (4x4 numpy array); transfroms points from camera to map frame
            pixel_offsets   the (row,col) offset of the first pixel of depth_img (non-zero when depth_img is a crop from the full depth image)
        """
        
        # project every pixel of depth image to its 3D point position
        pts_img = self.projectDepthTo3D(depth_img, self.projMat, pixel_offsets)

        # reshape into columns of projected points
        rows, cols = depth_img.shape
        pts = np.array(pts_img).reshape(3,rows*cols)

        # transform points to map coordinates
        R_map2cam = T_map2cam[0:3,0:3]
        p_map2cam = T_map2cam[0:3,3:]
        pts_map = np.matmul(R_map2cam, pts) + p_map2cam

        # clear depth image pixels located at or below ground level
        z_grid_map = pts_map[2,:].reshape(rows,cols)  # reshape z values to match depth image
        depth_img[z_grid_map <= gnd_height] = 0   # clear ground pixels
        depth_img[z_grid_map >= ceil_height] = 0  # clear ceiling pixels

        # # inefficient looped approach for ground removal
        # rot_map_cam = T_map2cam[0:3,0:3]
        # trans_map_cam = T_map2cam[0:3,3:]
        # for row_idx, row in enumerate(depth_img):
        #     for col_idx, depth in enumerate(row):
        #         if depth > 0:
        #             # print(f"({row_idx},{col_idx})")1
        #             row_idx_offset = row_idx + pixel_offsets[0]
        #             col_idx_offset = col_idx + pixel_offsets[1]
        #             ray = self.projectPixelTo3dRay([col_idx_offset, row_idx_offset], self.projMat)
        #             pt_cam = (ray*depth/1000.0)
        #             # convert the point w.r.t to the map
        #             pt_map = np.matmul(rot_map_cam, pt_cam) + trans_map_cam
        #             if pt_map[2,0] <= gnd_height:
        #                 depth_img[row_idx, col_idx] = 0


    def compute_vertical_pillar_pixels(self, pillarPt_map, T_cam2map, gnd_height, ceil_height, P: PinholeCameraModel.projectionMatrix=None, elevation_clipping=True):
        """
        Compute the image coordinates for the top and bottom points of a
        pillar that extends from ground to ceiling through a given point
        on the pillar.

        If elevation_clipping is False, then make pillar infinite vertical extent
        without clipping for ground and ceiling height

        NOTE: to simplify the implementation this routine assumes that the
              camera is oriented level with respect to roll axis (i.e.
              that the vertical direction is up in image coordinates)

            pillarPt_map    3D position of a point on the pillar in map coordinates
            T_cam2map       transformation from map coordinates to camera coordinates
        """

        if P is None:
            P = self.projMat

        # compute the top and bottom of the pillar in map coordinates
        bottom_map = np.array([pillarPt_map[0], pillarPt_map[1], gnd_height])
        top_map = np.array([pillarPt_map[0], pillarPt_map[1], ceil_height])

        # convert to camera coordinates
        bottom_cam = np.matmul(T_cam2map[0:3,0:3], bottom_map) + T_cam2map[0:3,3]
        top_cam = np.matmul(T_cam2map[0:3,0:3], top_map) + T_cam2map[0:3,3]

        # compute the pixel coordinates of the top and bottom of the pillar
        #
        #  NOTE: if the camera pitches sufficiently up or down, the top or bottom
        #        points on the pillar may become parallel or behind the camera
        #        image plane, which will mess up the projection, so we check for
        #        this condition
        # 
        #  NOTE: it is the bottom pixel not the top pixel that has the 
        #        largest pixel value since the y-axis is inverted in the image
        #
        if bottom_cam[2] < 0.1 and top_cam[2] < 0.1:
            # pillar effectively lies fully behind the camera
            return (None, None)
            
        elif bottom_cam[2] < 0.1:
            # bottom point of pillar is close to parallel with image plane 
            # => we may assume the pillar extends below the image
            v_bottom = self.caminfo.height-1

            top_pix = self.project3dToPixel(top_cam, P)
            v_top = top_pix[1]
            u = top_pix[0]

        elif top_cam[2] < 0.1:
            # top point of pillar is close to parallel with image plane 
            # => we may assume the pillar extends above the image
            v_top = 0

            bottom_pix = self.project3dToPixel(bottom_cam, P)
            v_bottom = bottom_pix[1]
            u = bottom_pix[0]

        else:
            bottom_pix = self.project3dToPixel(bottom_cam, P)
            top_pix = self.project3dToPixel(top_cam, P)

            v_bottom = int(bottom_pix[1])
            v_top = int(top_pix[1])

            # if either the top or bottom pixel extend far above or below
            # the image then use the other to estimate the x-position
            if v_bottom > self.caminfo.height * 2 and v_top < -self.caminfo.height:
                # both top and bottom points lie far outside image
                # => use both top and bottom points to estimate x position
                u = (bottom_pix[0] + top_pix[0]) // 2                
            if v_bottom > self.caminfo.height * 2:
                # only bottom point lies far outside image 
                # => use top point to estimate x position
                u = top_pix[0]
            elif v_top < -self.caminfo.height:
                # only top point lies far outside image 
                # => use bottom point to estimate x position
                u = bottom_pix[0]
            else:
                # both top and bottom lie close within the image boundary
                # => use both top and bottom points to estimate x position
                u = (bottom_pix[0] + top_pix[0]) // 2
            
        # with np.printoptions(precision=1, suppress=True):
        #     rospy.logwarn(f"bottom {bottom_cam}  top {top_cam}  u {u}  vt {v_top}  vb {v_bottom}")

        if elevation_clipping is False:
            # make pillar of infinite vertical extent
            # i.e., make pillar extend the full vertical extent of the image
            v_top = 0
            v_bottom = self.caminfo.height-1
        else:
            # ensure pixel values lie within the image bounds
            if u < 0 or u >= self.caminfo.width or \
                    v_bottom < 0 or v_top > self.caminfo.height:
                # pillar lies fully outside the bounds of the image
                return (None, None)
            v_top = max(0, v_top)
            v_bottom = min(self.caminfo.height-1, v_bottom)

        return (np.array([u, v_bottom]), np.array([u, v_top]))
    