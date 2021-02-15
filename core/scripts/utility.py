import copy
import math
import numpy as np
import cv2
import sys

from PyQt5 import QtGui


def print_error(msg):
    sys.stderr.write(msg + '\n')

class LineSegment:

    def __init__(self):
        self.v0 = np.array([0., 0.])
        self.v1 = np.array([0., 0.])


class Rectangle:

    def __init__(self):
        self.ctr = np.array([0., 0.])
        self.axis = np.array([[1., 0.], [0., 1.]])  # rectangle axis orientations: default [x-axis, y-axis]
        self.extent = np.array([1., 1.])            # half-lengths along each axis

    # these "side" names assume default axis orientation of [x-axis, y-axis]
    def left_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr - self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        LS.v1 = self.ctr - self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        return LS

    def right_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr + self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        LS.v1 = self.ctr + self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        return LS

    def upper_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr - self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        LS.v1 = self.ctr + self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        return LS

    def lower_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr - self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        LS.v1 = self.ctr + self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        return LS

    def copy(self):
        return copy.deepcopy(self)

class Ellipse:
    def __init__(self):
        self.ctr = np.array([0., 0.])
        self.axis = np.array([[1., 0.], [0., 1.]])  # ellipse axis: default [x-axis, y-axis]
        self.extent = np.array([1., 1.])            # half-lengths along each axis

    def copy(self):
        return copy.deepcopy(self)

    def get_matrix(self):
        # Compute the ellipse matrix
        # D is the diagonal vector of inverse half-length ellipse extents
        d1 = self.extent[0] ** 2.
        d2 = self.extent[1] ** 2.
        eps = 0.0001
        if (d1 < eps or d2 < eps):
            print("WARNING: ellipse with zero extent")
            print("  extent: {}".format(self.extent))
            print("  d1: {}, d2: {}".format(d1,d2))
            return None
        else:
            D2 = np.array([[1./d1, 0.], [0., 1./d2]])
            # V is 2x2 matrix whose columns are the rectangle axis
            V = np.array([[self.axis[0][0], self.axis[1][0]], [self.axis[0][1], self.axis[1][1]]])
            #return V * D2 * np.transpose(V)
            return np.matmul(np.matmul(V,D2), np.transpose(V))

def cv2_rotate(img, angle, scale=1):
    (rows, cols) = img.shape[:2]
    rotMat = cv2.getRotationMatrix2D((cols/2, rows/2), angle, scale)
    return cv2.warpAffine(img, rotMat, (cols, rows))

def cv2_smart_rotate(mat, angle):
    """
    Rotates an image (angle in degrees) and expands image to avoid cropping
    """

    height, width = mat.shape[:2] # image shape has 3 dimensions
    image_center = (width/2, height/2) # getRotationMatrix2D needs coordinates in reverse order (width, height) compared to shape

    rotation_mat = cv2.getRotationMatrix2D(image_center, angle, 1.)

    # rotation calculates the cos and sin, taking absolutes of those.
    abs_cos = abs(rotation_mat[0,0]) 
    abs_sin = abs(rotation_mat[0,1])

    # find the new width and height bounds
    bound_w = int(height * abs_sin + width * abs_cos)
    bound_h = int(height * abs_cos + width * abs_sin)

    # subtract old image center (bringing image back to origo) and adding the new image center coordinates
    rotation_mat[0, 2] += bound_w/2 - image_center[0]
    rotation_mat[1, 2] += bound_h/2 - image_center[1]

    # rotate image with the new bounds and translated rotation matrix
    rotated_mat = cv2.warpAffine(mat, rotation_mat, (bound_w, bound_h))
    return rotated_mat

def project_point_to_rect(pt, rect):
    """
    Returns the projected position of a 2D point onto a 2D rectangle.
    If the point lies within the rectangle, then the position of the point is returned.
    If the point lies outside the rectangle, then the point on the rectangle boundary
    closest to the point outside the rectangle is returned.
    :param pt: 1x2 numpy array
    :param rect: utility.Rectangle object
    :return: 1x2 numpy array
    """

    # check if point lies within the rectangle
    if rect_contains_point_offset(rect, pt - rect.ctr):
        # point lies within rectangle
        return pt

    else:

        # Rotate space such that rectangle is axis-aligned with axis0 = [1,0] and axis1 = [0,1].
        R = np.array([rect.axis[0], rect.axis[1]])
        # Also, to simplify determination of the boundary location closest to the point
        # apply a skew factor to the Euclidean space, transforming the rectangle
        # into a square
        x_skew = rect.extent[1] / rect.extent[0]

        rect2 = Rectangle()
        rect2.ctr = np.matmul(R, rect.ctr)
        rect2.ctr[0] *= x_skew
        rect2.extent = rect.extent
        rect2.extent[0] *= x_skew
        pt2 = np.matmul(R, pt)
        pt2[0] *= x_skew

        # to simplify determination of the boundary location closest to the point
        # apply a skew factor to the Euclidean space, transforming the rectangle
        # into a square
        #x_skew = rect.extent[1] / rect.extent[0]
        #rect_skew = rect.copy()
        #rect_skew.ctr[0] *= x_skew
        #rect_skew.extent[0] *= x_skew
        #pt_skew = copy.deepcopy(pt)
        #pt_skew[0] *= x_skew

        # compute the point of intersection between the rectangle boundary and
        # the line segment connecting the rectangle center point to the point
        # outside the rectangle
        ctr_offset = pt2 - rect2.ctr
        angle = compute_angle(ctr_offset)
        if angle >= -45. and angle < 45.:
            rect_edge = rect2.right_side()
        elif angle >= 45. and angle < 135.:
            rect_edge = rect2.upper_side()
        elif (angle >= 135. and angle <= 180.) \
                or (angle >= -180. and angle < -135.):
            rect_edge = rect2.left_side()
        elif angle >= -135. and angle < -45.:
            rect_edge = rect2.lower_side()
        else:
            print("ERROR: no rect edge selected")
            print("Terminating Program")
            assert False
        LS = LineSegment()
        LS.v0 = rect2.ctr
        LS.v1 = rect2.ctr + ctr_offset
        intersection = line_segment_intersection(LS, rect_edge)
        if intersection is None:
            print("ERROR: expected point of intersection not found")
            print("Terminating Program")
            assert False
        else:
            # compute the unrotated, un-skewed point of projection
            proj_pt = np.array([intersection[0] / x_skew, intersection[1]])
            return np.matmul(np.transpose(R), proj_pt)

def compute_angle(v):
    return math.degrees(math.atan2(v[1], v[0]))


def fit_ellipse_to_bbox(bbox):
    """bbox format:  [xmin, ymin, xmax, ymax]
       returns ellipse with the default axis format [x-axis, y-axis]"""
    E = Ellipse()
    E.ctr[0] = (bbox[0] + bbox[2]) / 2.
    E.ctr[1] = (bbox[1] + bbox[3]) / 2.
    bbox_w, bbox_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    E.extent[0] = bbox_w / 2.
    E.extent[1] = bbox_h / 2.
    return E

# Uses method: https://www.geometrictools.com/Documentation/IntersectionRectangleEllipse.pdf
#
# inputs:
#   Note: all values below are 1D arrays with 2 elements representing 2D points;
#         the array[2] values belows are arrays holding two 1D array values
#
#   E.ctr           ellipse center (2 element array)
#   E.axis[2]       major / minor axis (2D array)
#   E.extent[2]     half-lengths along major / minor axis
#   R.ctr           rectangle centerpoint (2 element array)
#   R.axis[2]       major and minor axis  (2D array)
#   R.extent[2]     half lengths along major / minor axis
def ellipse_intersects_rect(E, R):

    # Compute the ellipse matrix
    E_matrix = E.get_matrix()

    # Translate so ellipse center is at origin
    # C represents rectangle center; K is for ellipse center
    # CmK is the position of the rectangle center relative to the ellipse center
    CmK = R.ctr - E.ctr

    # check if ellipse center is in the rectangle
    if rect_contains_point_offset(R, -CmK):
        return True

    # Check if any rectangle vertex is within the ellipse
    PmK = []
    j = 0
    s1 = -1
    for i1 in range(0, 2):
        s0 = -1
        for i0 in range(0, 2):
            PmK.append(CmK + s0*R.extent[0]*R.axis[0] + s1*R.extent[1]*R.axis[1])
            if ellipse_contains_point_offset(E_matrix, PmK[j]):
                return True
            s0 += 2
            j += 1
        s1 += 2

    # Check if any rectangle edge overlaps with ellipse
    edge = [[0,1], [1,3], [3,2], [2,0]]
    for j in range(0, 4):
        if ellipse_overlaps_edge(E_matrix, PmK[edge[j][0]], PmK[edge[j][1]]):
            return True

    return False


def ellipse_contains_point_offset(E_matrix, PmK):
    return np.dot(PmK, np.dot(E_matrix, PmK)) <= 1


def ellipse_overlaps_edge(E_matrix, P0mK, P1mK):
    D = P1mK - P0mK
    MP0mK = np.dot(E_matrix, P0mK)
    q0 = np.dot(P0mK, MP0mK) - 1.
    q1 = np.dot(D, MP0mK)
    q2 = np.dot(D, np.dot(E_matrix, D))
    discriminant = q1**2. - q0*q2
    if discriminant >= 0:
        # the line containing P0 and P1 intersects the ellipse. Determine
        # whether the segment connecting P0 and P1 intersects the ellipse.
        rootDiscr = math.sqrt(discriminant)
        t0 = (-q1 - rootDiscr) / q2
        t1 = (-q1 + rootDiscr) / q2
        return line_segments_overlap([0., 1.], [t0, t1])
    else:
        return False


def line_segments_overlap(segA, segB):
    return segA[0] < segB[1] and segA[1] > segB[0]

def line_segment_intersection(LS1, LS2):
    """This implementation follows the line-line intersection method described at
    https://www.topcoder.com/community/data-science/data-science-tutorials/geometry-concepts-line-intersection-and-its-applications/"""

    # compute line segments to line format:
    #  Ax + By = C

    y1, y2 = LS1.v0[1], LS1.v1[1]
    x1, x2 = LS1.v0[0], LS1.v1[0]
    A1 = y2 - y1
    B1 = x1 - x2
    C1 = A1*x1 + B1*y1

    y1, y2 = LS2.v0[1], LS2.v1[1]
    x1, x2 = LS2.v0[0], LS2.v1[0]
    A2 = y2 - y1
    B2 = x1 - x2
    C2 = A2*x1 + B2*y1

    # now solve for the point of intersection
    eps1 = 0.0001
    det = A1*B2 - A2*B1
    if det > -eps1 and det < eps1:
        # lines are approximately parallel
        return None
    else:
        x = (B2*C1 - B1*C2)/det
        y = (A1*C2 - A2*C1)/det

        # check that the point of intersection lies on each line segment
        eps2 = 0.01
        if min(x1,x2) - eps2 > x or x > max(x1,x2) + eps2:
            return None
        else:
            return np.array([x, y])

def rect_contains_point_offset(R, V):
    return abs(np.dot(R.axis[0], V)) <= R.extent[0] and \
           abs(np.dot(R.axis[1], V)) <= R.extent[1]

def opencv_img_to_qimage(cv_im):
    if cv_im.size == 0:
        print('WARNING: OpenCV image size is 0, returning empty image')
        return QtGui.QImage()
    else:
        # BGR
        if len(cv_im.shape) == 3:
            h, w, bytesPerPixel = cv_im.shape
            bytesPerLine = bytesPerPixel * w
            cv_im = cv2.cvtColor(cv_im, cv2.COLOR_BGR2RGB)
            qimage = QtGui.QImage(cv_im.data, w, h, bytesPerLine, QtGui.QImage.Format_RGB888)
        # Grayscale
        elif len(cv_im.shape) == 2:
            h, w = cv_im.shape
            bytesPerLine = 3 * w
            cv_im3 = np.zeros((h, w, 3), np.uint8)
            cv_im3[:, :, 0], cv_im3[:, :, 1], cv_im3[:, :, 2] = cv_im, cv_im, cv_im
            qimage = QtGui.QImage(cv_im3.data, w, h, bytesPerLine, QtGui.QImage.Format_RGB888)
        return qimage

