import grpc
from lxml import etree
from fastapi import APIRouter, Request
from fastapi.responses import Response

from service_a.grpc_client import get_availability

router = APIRouter()

SOAP_NS = "http://schemas.xmlsoap.org/soap/envelope/"
SERVICE_NS = "http://scm-4380.training/soap"


def soap_fault(code, message):
    envelope = etree.Element(
        f"{{{SOAP_NS}}}Envelope",
        nsmap={"soap": SOAP_NS}
    )

    body = etree.SubElement(envelope, f"{{{SOAP_NS}}}Body")
    fault = etree.SubElement(body, f"{{{SOAP_NS}}}Fault")

    etree.SubElement(fault, "faultcode").text = code
    etree.SubElement(fault, "faultstring").text = message

    return Response(
        content=etree.tostring(envelope, xml_declaration=True),
        media_type="text/xml",
        status_code=500
    )


@router.post("/soap")
async def soap_endpoint(request: Request):

    try:
        xml_data = await request.body()

        root = etree.fromstring(
            xml_data,
            parser=etree.XMLParser(
                resolve_entities=False,
                no_network=True
            )
        )

        resource = root.find(
            f".//{{{SERVICE_NS}}}resource_id"
        )

        if resource is None or not resource.text:
            return soap_fault(
                "Client",
                "Invalid resource ID"
            )

        resource_id = resource.text.strip()

        remaining = get_availability(resource_id)

        envelope = etree.Element(
            f"{{{SOAP_NS}}}Envelope",
            nsmap={"soap": SOAP_NS}
        )

        body = etree.SubElement(
            envelope,
            f"{{{SOAP_NS}}}Body"
        )

        result = etree.SubElement(
            body,
            f"{{{SERVICE_NS}}}GetAvailabilityResponse"
        )

        etree.SubElement(
            result,
            f"{{{SERVICE_NS}}}remaining_capacity"
        ).text = str(remaining)

        return Response(
            content=etree.tostring(
                envelope,
                xml_declaration=True
            ),
            media_type="text/xml"
        )

    except grpc.RpcError as error:

        if error.code() == grpc.StatusCode.NOT_FOUND:
            return soap_fault(
                "Client",
                "Resource not found"
            )

        return soap_fault(
            "Server",
            "Capacity service unavailable"
        )

    except etree.XMLSyntaxError:
        return soap_fault(
            "Client",
            "Invalid XML request"
        )