# GoDaddy Domain MCP Server

This project is an **MCP (Model Context Protocol) Server** that integrates with the GoDaddy OTE (sandbox) API to provide reliable and high-performance domain tooling. It exposes multiple tools for checking domain availability, searching domain ideas, selecting domains under a budget, and purchasing domains, all accessible via MCP clients such as Postman or compatible AI assistants.

The server is built using:

* FastMCP
* Async GoDaddy HTTP client
* Structured retry logic
* Streamable HTTP MCP transport

---

## ✅ Features

### **1️⃣ Single Domain Availability**

Checks if a single domain is available and returns normalized price + status.

Tool:

```
check_domain_availability
```

---

### **2️⃣ Bulk Availability Checking**

Supports checking **multiple domains in one request** using GoDaddy’s bulk availability API.

Tool:

```
check_domains_availability
```

---

### **3️⃣ Domain Search**

Generates domain candidates (prefix/suffix/tld expansion) and checks availability in bulk.

Tool:

```
search_domains
```

---

### **4️⃣ Budget-Aware Smart Selection**

Searches domains, ranks them by price + closeness, and selects only domains under a budget.

Tool:

```
search_domains_under_budget
```

Supports:

* Budget awareness
* Ranking quality

---

### **5️⃣ Domain Purchase Support**

Allows **programmatic purchasing of domains** (OTE sandbox only by default).

Tool:

```
purchase_domain
```

Returns:

* Success status
* Order ID
* Currency
* Total price
* Raw API payload

---

## 🔄 Retry + Resilience

The system includes:

* Built-in retry logic
* Exponential backoff
* Graceful timeout handling
* Diagnostic reporting

A dedicated stress test script validates behavior under heavy concurrency.

---

## 🧪 Stress Testing

A stress testing harness is included (`godaddy_retry_stresstest.py`) which:

* Fires massive concurrent availability requests
* Observes GoDaddy rate limits
* Verifies retry handling
* Ensures safe degradation instead of failures

Results confirmed:

* GoDaddy handles ~50 parallel calls fine
* With sustained load, throttling kicks in
* Our retry logic behaves safely and predictably

---

## 🛠️ Running the Server

Start the MCP server:

```
uv run python src/server.py
```

Then connect via:

* Postman MCP client
* Custom HTTP MCP client
* Compatible AI toolchain

---

## ⚙️ Environment

Requires GoDaddy OTE credentials:

```
GODADDY_API_KEY=
GODADDY_API_SECRET=
```

---

## 📌 Notes

* Uses **GoDaddy OTE (Sandbox)** environment by default
* Prices are returned in **micro-units** by GoDaddy and normalized in budget tools
* Purchase works only against sandbox unless switched to production

---

## ✅ Status

✔️ Availability working
✔️ Bulk availability working
✔️ Domain search working
✔️ Budget ranking working
✔️ Purchase working
✔️ Stress tested

---