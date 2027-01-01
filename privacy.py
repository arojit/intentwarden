import json
import uuid

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)

from mcp.types import (
    CallToolResult,
    TextContent
)

from pseudonyms import PseudonymStore


class Transaction(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="ignore"
    )

    tenant: str

    customer_id: str = Field(
        min_length=1,
        max_length=100
    )

    transaction_amount: int = Field(
        ge=0,
        le=10**12
    )

    currency: Literal[
        "USD",
        "INR",
        "EUR"
    ]

    transaction_status: Literal[
        "SUCCESS",
        "PENDING",
        "FAILED"
    ]

    phone: str | None = None


class PrivacyGuard:

    def __init__(self, store: PseudonymStore):
        self.store = store
    
    def customer_alias(
        self,
        tenant: str,
        customer_id: str,
    ) -> str:

        if tenant != self.store.tenant:
            raise ValueError("TENANT_MISMATCH")

        if not customer_id.strip():
            raise ValueError("INVALID_CUSTOMER_ID")

        return self.store.alias(
            "CUSTOMER_ID",
            customer_id,
        )
    

    def mask_phone(
        self,
        phone: str | None
    ) -> str | None:

        if not phone:
            return None

        if len(phone) < 4:
            return None

        suffix = phone[-4:]

        if not suffix.isascii():
            return None

        if not suffix.isdigit():
            return None

        return "***" + suffix

    def sanitize(
        self,
        result: CallToolResult,
        tenant: str,
        role: str,
        task: str
    ) -> CallToolResult:

        # 1. Reject upstream errors
        if result.isError:

            raise ValueError(
                "UPSTREAM_ERROR"
            )

        # 2. Retrieve structured response
        raw = result.structuredContent

        if not isinstance(raw, dict):

            raise ValueError(
                "INVALID_RESPONSE_STRUCTURE"
            )

        # 3. Validate transaction schema
        transaction = Transaction.model_validate(
            raw
        )

        # 4. Verify tenant isolation
        if transaction.tenant != tenant:

            raise ValueError(
                "TENANT_MISMATCH"
            )

        # 5. Select common approved fields
        data = transaction.model_dump(
            include={
                "transaction_amount",
                "currency",
                "transaction_status"
            }
        )

        # 6. Customer support policy
        if (
            role == "support"
            and task == "contact_check"
        ):

            data["customer_ref"] = (
                self.customer_alias(
                    tenant,
                    transaction.customer_id
                )
            )

            phone_hint = self.mask_phone(
                transaction.phone
            )

            if phone_hint:

                data["phone_hint"] = phone_hint

        # 7. Financial analyst policy
        elif (
            role == "analyst"
            and task == "transaction_summary"
        ):

            pass

        # 8. Deny unknown policy combinations
        else:

            raise ValueError(
                "RESPONSE_POLICY_DENIED"
            )

        # 9. Reconstruct sanitized MCP result
        return CallToolResult(

            content=[
                TextContent(
                    type="text",
                    text=json.dumps(data)
                )
            ],

            structuredContent=data,

            isError=False
        )