"""visible_shape: how wrong a defensive shape measured from broadcast tracking is when the camera hides players, and
how to correct it.

Arrays in, arrays out; importing loads no data.  Public API:
  camera     in_view, points_in_polygons, donor_candidates, pick_donors, donor_views
  measures   line_height, width, depth, area, hull_area, shape_measures, full_measures, METRICS, variance_components
  frames     Frames, canonical
  fillin     ball_cell, role_group_map, FillTable, fit_fill_table, fill_hidden
  estimator  ridge_fit, ridge_predict, select_lambda, ball_features, estimator_features, VisibleShapeModel, LAMBDAS
  harness    evaluate, METHODS
  skillcorner (loaders for SkillCorner's open data; read files only when called), orientation (the half-time guard)
"""
from .camera import donor_candidates, donor_views, in_view, pick_donors, points_in_polygons
from .estimator import (LAMBDAS, VisibleShapeModel, ball_features, estimator_features, ridge_fit, ridge_predict,
                        select_lambda)
from .fillin import FillTable, ball_cell, fill_hidden, fit_fill_table, role_group_map
from .frames import Frames, canonical
from .harness import METHODS, evaluate
from .measures import (METRICS, area, depth, full_measures, hull_area, line_height, shape_measures,
                       variance_components, width)

__version__ = '0.3.0'

__all__ = ['in_view', 'points_in_polygons', 'donor_candidates', 'pick_donors', 'donor_views',
           'line_height', 'width', 'depth', 'area', 'hull_area', 'shape_measures', 'full_measures', 'METRICS',
           'variance_components', 'Frames', 'canonical', 'ball_cell', 'role_group_map', 'FillTable', 'fit_fill_table',
           'fill_hidden', 'ridge_fit', 'ridge_predict', 'select_lambda', 'ball_features', 'estimator_features',
           'VisibleShapeModel', 'LAMBDAS', 'evaluate', 'METHODS']
