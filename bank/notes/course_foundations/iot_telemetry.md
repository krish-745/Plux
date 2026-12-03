---
id: note_course_iot_telemetry
title: Sensor telemetry, MQTT and local processing
graph: cs
course_code: CSX27
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: iot_architecture_layers, w: 0.20}
  - {skill: sensor_types, w: 0.15}
  - {skill: constrained_environments, w: 0.15}
  - {skill: mqtt, w: 0.30}
  - {skill: iot_processing_topologies, w: 0.20}
sources:
  - title: OASIS MQTT Version 5.0, §§3.3 and 4.3, publish packets and quality of service
    url: https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html
    licence: OASIS Standard, reference link
  - title: W3C Web of Things Architecture 1.1, architecture and deployment patterns
    url: https://www.w3.org/TR/wot-architecture11/
    licence: W3C Document License
---

A simple IoT system starts with a sensor that converts a physical quantity into a reading. A device adds a unit, timestamp and identity. A network carries the reading to a gateway or an application. The application uses it to make a display, store a history or request an actuator action. These roles help locate a failure. A flat reading can mean the sensor is stuck, the gateway is replaying old data, or the application is showing the last value it received.

Choose sensors by range, accuracy, response time, and power. A thermistor changes resistance with temperature and needs a measurement circuit and a conversion curve. A digital temperature sensor may return a value ready for the device to read, but its resolution and accuracy still matter. A moisture sensor measures a different quantity and can require calibration in the actual soil. The device should preserve units so the receiving application interprets each reading correctly.

## Put processing where it belongs

Battery-powered devices often have tight limits on radio time, memory and processing. Sending every reading can consume more energy than sampling locally and sending a summary. Local decisions also help when the connection is intermittent. Historical comparisons across many sites are usually easier with a server. Choose what the application must do offline, how much history the device can buffer, and which readings it can safely discard under backpressure.

MQTT uses publish and subscribe. A device publishes to a topic on a broker, and subscribers ask the broker for topics they need. The publisher and subscriber can run independently. A topic name helps the system route messages, while the payload carries the measurements. Topic names do not authenticate users. A broker can restrict which identities may publish or subscribe to particular topics.

MQTT quality of service specifies the delivery behaviour of the protocol exchange. At QoS 0 messages can be lost. At QoS 1 the receiver can see duplicates. QoS 2 uses a stronger exchange to avoid duplicate delivery within its protocol scope, with additional messages. Even then, a system can generate two separate publications for one measurement. Use a measurement identifier when repeated processing has consequences.

## Worked example

A greenhouse node samples temperature every minute. It calculates a five-minute average locally and publishes a payload with a device ID, the five-minute window, the value and the unit. The dashboard subscribes to temperature summaries. With QoS 1, the storage service can use the pair of device ID and window as a key so that a duplicate summary updates the same record.

Suppose a connection drops for fifteen minutes. The node can buffer three five-minute summaries, each carrying its original time. When it reconnects, the server can distinguish delayed data from recent data. A rule that turns a fan on promptly during overheating should be able to act locally if it must work during a network outage.

## Check yourself

If the broker delivers the same summary twice, how many records should storage keep? With the same device ID and window, one. If two devices publish summaries for that window, keep two records because the device IDs differ.

Further reading [the MQTT standard, §§3.3 and 4.3](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html) and [Web of Things architecture](https://www.w3.org/TR/wot-architecture11/).
