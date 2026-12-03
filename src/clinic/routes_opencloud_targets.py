"""Read-only navigation for the clinic OpenCloud save dialog."""
from flask import Blueprint, jsonify, request
from flask_login import login_required

from src.clinic import opencloud_targets
from src.clinic.opencloud_transport import CloudError

blueprint = Blueprint('clinic_opencloud_targets', __name__, url_prefix='/api/clinic/v1/opencloud')


@blueprint.after_request
def _private(response):
    response.headers['Cache-Control'] = 'private, no-store'
    return response


@blueprint.errorhandler(CloudError)
def _cloud_error(error):
    return jsonify(error=error.code, message=error.message), error.status


@blueprint.get('/targets')
@login_required
def targets():
    return jsonify(opencloud_targets.targets(request.args.get('cursor')))


@blueprint.get('/folders')
@login_required
def folders():
    return jsonify(opencloud_targets.folders(request.args.get('parent'), request.args.get('cursor')))
