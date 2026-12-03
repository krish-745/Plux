---
id: note_priority_software_http_https
title: HTTP request methods and response semantics
graph: cs
course_code: x_l1_core_cs
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_http_https, w: 1.0}
sources:
  - title: "RFC 9110, HTTP Semantics, sections 9 and 15"
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    licence: IETF Trust Legal Provisions
  - title: "RFC 5789, PATCH Method for HTTP, section 2"
    url: https://www.rfc-editor.org/rfc/rfc5789.html#section-2
    licence: IETF Trust Legal Provisions
---

HTTP specifies the meaning of requests and responses. A request identifies its method and target, and may carry headers or content. The response has a status code, headers and potentially content. HTTPS carries those exchanges over an encrypted connection. The client still chooses an HTTP method and still interprets the status code the same way. First reason about the application exchange. Then ask what the connection needs to protect while transporting it.

## Method guarantees

A safe method asks the server to retrieve information without a client-requested state change. GET and HEAD are safe. HEAD describes a representation without sending its content. A request can cause incidental logging even when its method is safe. This distinction matters because automated clients can fetch safe links speculatively. A product should use a method with suitable state-change semantics for actions such as deleting a saved draft.

An idempotent method has the same intended server effect when the same request is repeated as it has when the request is performed once. Safe methods are idempotent. PUT and DELETE are also idempotent under the standard method definitions. The response can differ between repeats. The second deletion might report a missing resource while the intended state remains a resource absent. POST and PATCH have no general idempotency guarantee. An application can document a narrower guarantee for a particular operation, such as accepting an operation identifier and remembering the first successful result.

## Status codes

Choose the code that matches the condition, at the level of specificity the client needs. A successful creation can use 201 and identify the new resource with Location. A successful operation with no response content can use 204. An accepted request whose processing may still be underway can use 202. A conflict with the current state of the resource can use 409. A conditional GET can use 304 when the client's validator shows that its cached representation remains usable. The client should interpret that response using the cache entry it already has.

## Worked example

Imagine a note service. A client submits a new note. The server stores it immediately and returns a 201 response with its address. Later the client gets that note and records the returned validator. On its next conditional GET, the server sees that the validator still matches and returns 304. The client reads the old body from its cache. Finally, the client deletes the note. A 204 response confirms that the deletion finished without sending a response body.

## Check yourself

Suppose that the delete response was lost. Classify the DELETE method under standard semantics before deciding how to handle a retry. It is idempotent because a second application of the same deletion aims at the same resulting state. The client should still interpret a new response in context and account for application rules such as concurrent recreation.
