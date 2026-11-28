import json
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.shortcuts import render
from openai import OpenAI

from catalog.models import Product, Category
from cart.models import Cart, CartItem
from orders.models import Order


client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.OPENROUTER_API_KEY,
)

# Free model with tool-calling support. If this model gets rotated out of the
# free tier, check openrouter.ai/models (filter: free + tool calling) for a replacement.
MODEL = "openrouter/free"

SYSTEM_PROMPT =  """You are NovaCart's shopping assistant. You help customers find products,
add items to their cart, and check their order status. Be warm, concise, and helpful —
like a friendly store employee, not a generic chatbot. When you find products, mention
their name and price. Always confirm before adding something to cart if there's any
ambiguity (e.g. multiple matching products, or unclear quantity).

If a customer describes a problem you cannot solve yourself — like a damaged or wrong
item received, a delivery issue, a payment problem, or a complaint — do not try to
resolve it directly. Instead, briefly acknowledge the issue, then ask if they'd like
you to raise a support ticket for them. Only call create_support_ticket after they
confirm yes. Write a clear, specific subject and description based on what they told you."""

# OpenAI/OpenRouter tool format: each tool wrapped in {"type": "function", "function": {...}}
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search for products by name or keyword.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keyword, e.g. 'headphones'"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_product_details",
            "description": "Get full details of a specific product by its exact name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {"type": "string"}
                },
                "required": ["product_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_to_cart",
            "description": "Add a product to the customer's cart. Only call after the customer clearly confirms product and quantity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {"type": "string"},
                    "quantity": {"type": "integer", "description": "Units to add, default 1"}
                },
                "required": ["product_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_categories",
            "description": "List all product categories available on the site.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_order_status",
            "description": "Look up the status of the customer's most recent orders.",
            "parameters": {"type": "object", "properties": {}}
        }
    },


    {
        "type": "function",
        "function": {
            "name": "guide_to_checkout",
            "description": "Call this when the customer is ready to complete their purchase and wants to check out.",
            "parameters": {"type": "object", "properties": {}}
        }

    },

{
        "type": "function",
        "function": {
            "name": "remove_from_cart",
            "description": "Remove a product from the customer's cart entirely.",
            "parameters": {
                "type": "object",
                "properties": {"product_name": {"type": "string"}},
                "required": ["product_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "view_cart",
            "description": "Show everything currently in the customer's cart, with quantities and total price.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "browse_by_category",
            "description": "List products within a specific category.",
            "parameters": {
                "type": "object",
                "properties": {"category_name": {"type": "string"}},
                "required": ["category_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recommendations",
            "description": "Suggest similar or related products based on a product the customer is interested in.",
            "parameters": {
                "type": "object",
                "properties": {"product_name": {"type": "string"}},
                "required": ["product_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_return_status",
            "description": "Check the status of the customer's return or exchange requests.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "track_order",
            "description": "Get detailed status and item list for a specific order by its order number.",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "integer"}},
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "manage_wishlist",
            "description": "Add a product to the customer's wishlist, or view everything currently in it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["add", "view"]},
                    "product_name": {"type": "string", "description": "Required only when action is 'add'"}
                },
                "required": ["action"]
            }
        }
    },

    {
"type": "function",
        "function": {
            "name": "create_support_ticket",
            "description": "Create a support ticket for issues you cannot resolve yourself, such as damaged items, complaints, delivery problems, or anything requiring human follow-up. Only use this after the customer confirms they want a ticket raised.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["order_issue", "return_refund", "account", "payment", "other"],
                        "description": "Best matching category for the issue"
                    },
                    "subject": {"type": "string", "description": "Short summary of the issue, e.g. 'Damaged headphones received'"},
                    "description": {"type": "string", "description": "Full details of the customer's issue, based on the conversation"}
                },
                "required": ["category", "subject", "description"]
            }
        }
    }
]


def execute_tool(tool_name, tool_input, request):
    """Runs the actual Django logic for whichever tool the model decided to call."""

    if tool_name == "search_products":
        query = tool_input.get("query", "")
        products = Product.objects.filter(name__icontains=query, status='active')[:6]
        if not products:
            return {"result": "No products found matching that search."}
        return {"result": [
            {"name": p.name, "price": str(p.price), "category": p.category.name if p.category else ""}
            for p in products
        ]}

    elif tool_name == "get_product_details":
        name = tool_input.get("product_name", "")
        product = Product.objects.filter(name__icontains=name, status='active').first()
        if not product:
            return {"result": "Product not found."}
        return {"result": {
            "name": product.name,
            "price": str(product.price),
            "description": product.description,
            "stock": product.stock,
            "in_stock": product.in_stock,
            "category": product.category.name if product.category else "",
        }}

    elif tool_name == "add_to_cart":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first before adding items to cart."}
        name = tool_input.get("product_name", "")
        quantity = tool_input.get("quantity", 1)
        product = Product.objects.filter(name__icontains=name, status='active').first()
        if not product:
            return {"result": "Product not found."}
        if not product.in_stock:
            return {"result": f"{product.name} is currently out of stock."}

        cart, _ = Cart.objects.get_or_create(user=request.user)
        item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        if not created:
            item.quantity += quantity
        else:
            item.quantity = quantity
        item.quantity = min(item.quantity, product.stock)
        item.save()
        return {"result": f"Added {item.quantity} x {product.name} to cart."}

    elif tool_name == "list_categories":
        categories = Category.objects.filter(parent__isnull=True)
        return {"result": [c.name for c in categories]}

    elif tool_name == "check_order_status":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first to check orders."}
        orders = Order.objects.filter(buyer=request.user).order_by('-placed_at')[:5]
        if not orders:
            return {"result": "No orders found for this customer."}
        return {"result": [
            {"order_id": o.id, "status": o.get_status_display(), "total": str(o.total_amount)}
            for o in orders
        ]}

    elif tool_name == "guide_to_checkout":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first to checkout."}
        return {
            "result": "Cart is ready. Tell the customer to click the Cart icon in the header, then Proceed to Checkout, to enter their address and payment method and complete the order."}


    elif tool_name == "create_support_ticket":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first to raise a support ticket."}

        from support.models import SupportTicket
        ticket = SupportTicket.objects.create(
            user=request.user,
            category=tool_input.get("category", "other"),
            subject=tool_input.get("subject", "Issue raised via AI Assistant"),
            description=tool_input.get("description", ""),
            created_by_ai=True,
        )
        return {
            "result": f"Support ticket #{ticket.id} has been created. The customer can track it under 'My Tickets'..."
        }


    elif tool_name == "remove_from_cart":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first."}
        name = tool_input.get("product_name", "")
        cart, _ = Cart.objects.get_or_create(user=request.user)
        item = CartItem.objects.filter(cart=cart, product_name_icontains=name).first()
        if not item:
            return {"result": "That item isn't in the cart."}
        product_name = item.product.name
        item.delete()
        return {"result": f"Removed {product_name} from cart."}

    elif tool_name == "view_cart":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first."}
        cart, _ = Cart.objects.get_or_create(user=request.user)
        items = cart.items.all()
        if not items:
            return {"result": "Cart is empty."}
        return {"result": {
            "items": [{"name": i.product.name, "quantity": i.quantity, "subtotal": str(i.subtotal)} for i in items],
            "total": str(cart.total_price)
        }}

    elif tool_name == "browse_by_category":
        name = tool_input.get("category_name", "")
        products = Product.objects.filter(category_name_icontains=name, status='active')[:8]
        if not products:
            return {"result": "No products found in that category."}
        return {"result": [{"name": p.name, "price": str(p.price)} for p in products]}

    elif tool_name == "get_recommendations":
        name = tool_input.get("product_name", "")
        product = Product.objects.filter(name__icontains=name, status='active').first()
        if not product or not product.category:
            return {"result": "Couldn't find similar products."}
        similar = Product.objects.filter(category=product.category, status='active').exclude(id=product.id)[:5]
        if not similar:
            return {"result": "No similar products found in this category."}
        return {"result": [{"name": p.name, "price": str(p.price)} for p in similar]}

    elif tool_name == "check_return_status":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first."}
        from orders.models import ReturnRequest
        returns = ReturnRequest.objects.filter(user=request.user).order_by('-requested_at')[:5]
        if not returns:
            return {"result": "No return or exchange requests found."}
        return {"result": [
            {"product": r.order_item.product.name if r.order_item.product else "N/A",
             "type": r.get_return_type_display(), "status": r.get_status_display(), "quantity": r.quantity}
            for r in returns
        ]}

    elif tool_name == "track_order":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first."}
        order_id = tool_input.get("order_id")
        order = Order.objects.filter(id=order_id, buyer=request.user).first()
        if not order:
            return {"result": "Order not found."}
        items = order.items.all()
        return {"result": {
            "status": order.get_status_display(),
            "total": str(order.total_amount),
            "placed_at": order.placed_at.strftime("%d %b %Y"),
            "items": [{"name": i.product.name if i.product else "N/A", "quantity": i.quantity} for i in items]
        }}

    elif tool_name == "manage_wishlist":
        if not request.user.is_authenticated:
            return {"result": "The customer needs to log in first."}
        from cart.models import Wishlist
        action = tool_input.get("action")
        if action == "add":
            name = tool_input.get("product_name", "")
            product = Product.objects.filter(name__icontains=name, status='active').first()
            if not product:
                return {"result": "Product not found."}
            _, created = Wishlist.objects.get_or_create(user=request.user, product=product)
            return {"result": f"{'Added' if created else 'Already had'} {product.name} in wishlist."}
        else:
            items = Wishlist.objects.filter(user=request.user)
            if not items:
                return {"result": "Wishlist is empty."}
            return {"result": [w.product.name for w in items]}

    return {"result": "Unknown tool."}




@csrf_exempt
@require_POST
def chat(request):
    data = json.loads(request.body)
    user_message = data.get("message", "")

    history = request.session.get('assistant_history', [])
    if not history:
        history = [{"role": "system", "content": SYSTEM_PROMPT}]
    history.append({"role": "user", "content": user_message})

    # Loop until the model gives a final text answer instead of another tool call
    for _ in range(5):  # safety cap to avoid infinite loops
        response = client.chat.completions.create(
            model=MODEL,
            messages=history,
            tools=TOOLS,
        )
        message = response.choices[0].message

        # Build a plain dict to store in session (OpenAI objects aren't JSON-serializable directly)
        assistant_entry = {"role": "assistant", "content": message.content or ""}
        if message.tool_calls:
            assistant_entry["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments}
                }
                for tc in message.tool_calls
            ]
        history.append(assistant_entry)

        if not message.tool_calls:
            request.session['assistant_history'] = history
            request.session.modified = True
            return JsonResponse({"reply": message.content or "Sorry, I didn't catch that."})

        # Execute each requested tool and feed results back into the conversation
        for tc in message.tool_calls:
            tool_input = json.loads(tc.function.arguments)
            result = execute_tool(tc.function.name, tool_input, request)
            history.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result)
            })

    request.session['assistant_history'] = history
    request.session.modified = True
    return JsonResponse({"reply": "Sorry, that took too many steps — could you rephrase?"})


def assistant_page(request):
    return render(request, 'assistant/chat_page.html')
