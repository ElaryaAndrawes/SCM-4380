import grpc
from unittest.mock import patch

from fastapi.testclient import TestClient
from lxml import etree

from service_a.main import app
from service_a.soap_service import SOAP_NS, SERVICE_NS


client = TestClient(app)


def soap_request(resource_id="4380-R1"):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope
    xmlns:soap="{SOAP_NS}"
    xmlns:tns="{SERVICE_NS}">
    <soap:Body>
        <tns:GetAvailability>
            <tns:resource_id>{resource_id}</tns:resource_id>
        </tns:GetAvailability>
    </soap:Body>
</soap:Envelope>""".encode("utf-8")


def grpc_error(status):
    error = grpc.RpcError()
    error.code = lambda: status
    return error


def test_soap_valid_response():

    with patch(
        "service_a.soap_service.get_availability",
        return_value=4397
    ):
        response = client.post(
            "/soap",
            content=soap_request(),
            headers={"Content-Type": "text/xml"}
        )

    assert response.status_code == 200

    root = etree.fromstring(response.content)

    remaining = root.find(
        f".//{{{SERVICE_NS}}}remaining_capacity"
    )

    assert remaining is not None
    assert remaining.text == "4397"


def test_soap_invalid_resource():

    with patch(
        "service_a.soap_service.get_availability",
        side_effect=grpc_error(grpc.StatusCode.NOT_FOUND)
    ):
        response = client.post(
            "/soap",
            content=soap_request("INVALID-R99"),
            headers={"Content-Type": "text/xml"}
        )

    assert response.status_code == 500
    assert b"Resource not found" in response.content
    assert b"Fault" in response.content


def test_soap_missing_resource():

    invalid_request = f"""
    <soap:Envelope xmlns:soap="{SOAP_NS}">
        <soap:Body>
            <GetAvailability/>
        </soap:Body>
    </soap:Envelope>
    """

    response = client.post(
        "/soap",
        content=invalid_request,
        headers={"Content-Type": "text/xml"}
    )

    assert response.status_code == 500
    assert b"Invalid resource ID" in response.content


def test_soap_invalid_xml():

    response = client.post(
        "/soap",
        content="<invalid><xml>",
        headers={"Content-Type": "text/xml"}
    )

    assert response.status_code == 500
    assert b"Invalid XML request" in response.content


def test_soap_grpc_unavailable():

    with patch(
        "service_a.soap_service.get_availability",
        side_effect=grpc_error(grpc.StatusCode.UNAVAILABLE)
    ):
        response = client.post(
            "/soap",
            content=soap_request(),
            headers={"Content-Type": "text/xml"}
        )

    assert response.status_code == 500
    assert b"Capacity service unavailable" in response.content