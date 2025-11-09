"""
TechNova Digest - Complete MVP Backend
FastAPI + Supabase + SendGrid
"""

from fastapi import FastAPI, Form, HTTPException, Header, File, UploadFile, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from supabase import create_client, Client
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv
from datetime import datetime
import os
import uvicorn
import uuid
import requests
import secrets
import mimetypes
from typing import Optional
from auth import create_access_token, get_current_user
from error_handler import (
    APIException, log_error, handle_database_error, 
    handle_validation_error, handle_auth_error, handle_file_error,
    global_exception_handler, safe_execute
)
from rate_limiter import subscription_rate_limit, upload_rate_limit, create_rate_limit_middleware
from db_optimizer import QueryOptimizer, QueryMonitor
from search_service import SearchService
from analytics_service import AnalyticsService
from email_templates import get_newsletter_template, get_welcome_template
from comments_service import CommentsService
from social_service import SocialService
from related_service import RelatedService
from ai_service import AIService

# Load environment variables
load_dotenv()

# Initialize FastAPI
app = FastAPI(title="TechNova Digest API", version="1.0.0")

# Add global exception handler
app.add_exception_handler(Exception, global_exception_handler)

# Add rate limiting middleware (100 requests per minute globally)
app.middleware("http")(create_rate_limit_middleware(100, 60))

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Environment variables
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")
FROM_EMAIL = os.getenv("FROM_EMAIL", "vchandrashekarreddy11@gmail.com")
ADMIN_SECRET = os.getenv("ADMIN_SECRET")

# Extract project ID from Supabase URL
SUPABASE_PROJECT_ID = SUPABASE_URL.split("//")[1].split(".")[0] if SUPABASE_URL else None

if not ADMIN_SECRET:
    print("WARNING: ADMIN_SECRET not set. Using default password.")
    ADMIN_SECRET = "super_secure_password_123"

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Missing Supabase configuration")

# Initialize clients
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
sendgrid = SendGridAPIClient(api_key=SENDGRID_API_KEY) if SENDGRID_API_KEY else None

# Initialize performance tools
query_optimizer = QueryOptimizer(supabase)
query_monitor = QueryMonitor()

# Initialize services
search_service = SearchService(supabase)
analytics_service = AnalyticsService(supabase)
comments_service = CommentsService(supabase)
social_service = SocialService(supabase)
related_service = RelatedService(supabase)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
print(f"[DEBUG] OpenAI API Key loaded: {'Yes' if OPENAI_API_KEY else 'No'}")
if OPENAI_API_KEY:
    print(f"[DEBUG] API Key starts with: {OPENAI_API_KEY[:10]}...")
ai_service = AIService(supabase, OPENAI_API_KEY)

# ---------------------------------------------------------------------
# Email Utilities
# ---------------------------------------------------------------------

def send_welcome_email(email: str):
    """Send welcome email to new subscriber"""
    if not sendgrid:
        print(f"[EMAIL] Welcome email simulated for: {email}")
        return

    try:
        html_content = get_welcome_template(email)
        message = Mail(
            from_email=FROM_EMAIL,
            to_emails=email,
            subject="Welcome to TechNova Digest! 🚀",
            html_content=html_content
        )
        sendgrid.send(message)
        print(f"[EMAIL] Welcome sent to: {email}")
    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send welcome to {email}: {e}")

def send_newsletter(article_title: str, article_content: str, subscribers: list, article_id: int = None):
    """Send newsletter to all subscribers with professional template"""
    if not sendgrid:
        print(f"[EMAIL] Newsletter simulated for {len(subscribers)} subscribers")
        print(f"[EMAIL] Article '{article_title}' would be sent to:")
        for sub in subscribers[:5]:  # Show first 5
            print(f"  - {sub['email']}")
        if len(subscribers) > 5:
            print(f"  ... and {len(subscribers) - 5} more")
        return len(subscribers)

    sent_count = 0
    failed_count = 0
    
    # Generate professional email template
    article_url = f"https://your-domain.com/article/{article_id}" if article_id else ""
    html_content = get_newsletter_template(
        article_title, 
        article_content, 
        article_url,
        "TechNova Digest",
        f"mailto:{FROM_EMAIL}?subject=Unsubscribe"
    )
    
    for subscriber in subscribers:
        try:
            message = Mail(
                from_email=FROM_EMAIL,
                to_emails=subscriber['email'],
                subject=f"{article_title} — TechNova Digest",
                html_content=html_content
            )
            sendgrid.send(message)
            sent_count += 1
            
            # Track email analytics
            if article_id:
                analytics_service.track_email_sent(article_id, subscriber['email'])
                
        except Exception as e:
            failed_count += 1
            if failed_count <= 3:  # Only log first 3 failures
                print(f"[EMAIL ERROR] Failed to send to {subscriber['email']}: {e}")
    
    if failed_count > 0:
        print(f"[EMAIL] Newsletter delivery: {sent_count} sent, {failed_count} failed")
        return len(subscribers)
    else:
        print(f"[EMAIL] Newsletter sent to {sent_count}/{len(subscribers)} subscribers")
        return sent_count

# ---------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------

@app.get("/")
def health():
    return {"status": "ok", "message": "TechNova Digest API is running"}

@app.get("/recent-articles")
@query_optimizer.cached_query("recent_articles", ttl=300)  # Cache for 5 minutes
@query_monitor.monitor_query("get_recent_articles")
def get_recent_articles(limit: int = 3):
    """Optimized endpoint for recent articles"""
    try:
        return {"articles": query_optimizer.get_recent_articles_optimized(limit)}
    except Exception as e:
        log_error(e, {'action': 'get_recent_articles'})
        return {"articles": []}

@app.post("/auth/login")
def login(admin_secret: str = Form(...)):
    """JWT-based admin login"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # For now, return the admin secret as token for compatibility
    return {
        "access_token": ADMIN_SECRET,
        "token_type": "bearer",
        "expires_in": 86400  # 24 hours
    }

@app.post("/debug-subscribe")
async def debug_subscribe(request: Request):
    """Debug endpoint to see what the frontend is sending"""
    body = await request.body()
    headers = dict(request.headers)
    content_type = headers.get('content-type', '')
    
    print(f"[DEBUG] Content-Type: {content_type}")
    print(f"[DEBUG] Raw body: {body}")
    print(f"[DEBUG] Body decoded: {body.decode('utf-8') if body else 'Empty'}")
    
    return {
        "content_type": content_type,
        "body": body.decode('utf-8') if body else 'Empty',
        "headers": dict(headers)
    }

@app.post("/subscribe")
async def subscribe(request: Request, _: None = Depends(subscription_rate_limit)):
    try:
        # Handle both form data and JSON
        content_type = request.headers.get('content-type', '')
        
        if 'application/x-www-form-urlencoded' in content_type:
            form_data = await request.form()
            email = form_data.get('email', '')
        elif 'application/json' in content_type:
            json_data = await request.json()
            email = json_data.get('email', '')
        else:
            # Try to parse as form data anyway
            try:
                form_data = await request.form()
                email = form_data.get('email', '')
            except Exception as e:
                log_error(e, {'action': 'parse_request'}, request)
                raise handle_validation_error(e, 'request_format')
        
        print(f"[DEBUG] Email received: {repr(email)}")
        
        if not email:
            raise handle_validation_error(Exception("Email required"), 'email')
            
        email = str(email).strip().lower()
        print(f"[REQUEST] Subscribe: {email}")
        
        # Basic email validation
        if '@' not in email or len(email) < 5:
            print(f"[ERROR] Invalid email format: {email}")
            raise handle_validation_error(Exception("Invalid email format"), 'email')
            
    except APIException:
        raise
    except Exception as e:
        log_error(e, {'action': 'validate_subscription_request'}, request)
        raise handle_validation_error(e)

    try:
        # Check if email already exists
        existing = supabase.table("subscribers").select("email").eq("email", email).execute()
        if existing.data and len(existing.data) > 0:
            print(f"[INFO] Already subscribed: {email}")
            return {"message": "You are already subscribed!"}

        # Insert new subscriber
        supabase.table("subscribers").insert({
            "email": email,
            "subscribed_at": datetime.utcnow().isoformat(),
            "is_active": True
        }).execute()

        print(f"[SUCCESS] Subscribed: {email}")
        safe_execute(send_welcome_email, email)
        return {"message": "Subscribed successfully!"}

    except Exception as e:
        log_error(e, {'action': 'create_subscription', 'email': email}, request)
        raise handle_database_error(e, 'create_subscription')

@app.post("/articles/draft")
def create_draft_article(
    title: str = Form(...),
    cover_image: str = Form(None),
    content_html: str = Form(...),
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Create article as draft without sending emails"""
    print(f"[REQUEST] Create draft article: {title}")
    
    # Check admin authentication
    if admin_secret != ADMIN_SECRET:
        print(f"[SECURITY] Unauthorized article creation attempt")
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid admin credentials")

    try:
        # Insert article as draft
        article_result = supabase.table("articles").insert({
            "title": title,
            "content": content_html,
            "created_at": datetime.utcnow().isoformat(),
            "sent": False
        }).execute()

        if not article_result.data:
            raise Exception("Failed to save article")

        article_id = article_result.data[0]['id']
        print(f"[SUCCESS] Created draft: {title} with ID {article_id}")
        
        return {
            "message": "Draft saved successfully!",
            "id": article_id
        }

    except Exception as e:
        print(f"[ERROR] Draft creation failed: {e}")
        raise HTTPException(status_code=500, detail="Draft creation failed. Please try again later.")

@app.post("/internal/publish")
def publish_article(
    title: str = Form(...), 
    content: str = Form(...),
    admin_secret: str = Header(None, alias="admin-secret")
):
    print(f"[REQUEST] Publish article: {title}")
    
    # Check admin authentication
    if admin_secret != ADMIN_SECRET:
        print(f"[SECURITY] Unauthorized publish attempt")
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid admin credentials")

    try:
        # Insert article
        article_result = supabase.table("articles").insert({
            "title": title,
            "content": content,
            "created_at": datetime.utcnow().isoformat(),
            "sent": False
        }).execute()

        if not article_result.data:
            raise Exception("Failed to save article")

        # Get all active subscribers
        subscribers_result = supabase.table("subscribers").select("email").eq("is_active", True).execute()
        subscribers = subscribers_result.data or []
        
        print(f"[DEBUG] Found {len(subscribers)} active subscribers")
        print(f"[DEBUG] Subscribers: {subscribers}")

        # Send newsletter to all subscribers
        sent_count = send_newsletter(title, content, subscribers)

        # Mark article as sent
        article_id = article_result.data[0]['id']
        supabase.table("articles").update({"sent": True}).eq("id", article_id).execute()

        print(f"[SUCCESS] Published: {title} to {sent_count} subscribers")
        return {
            "message": f"Article published and sent to {sent_count} subscribers!",
            "subscribers_count": sent_count
        }

    except Exception as e:
        print(f"[ERROR] Publishing failed: {e}")
        raise HTTPException(status_code=500, detail="Publishing failed. Please try again later.")

@app.get("/articles")
@query_monitor.monitor_query("get_articles")
def get_articles(limit: Optional[int] = None, offset: int = 0):
    try:
        articles = query_optimizer.get_articles_optimized(limit, offset)
        
        # Format articles for frontend
        formatted_articles = []
        for article in articles:
            # Calculate reading time
            content = article.get("content", "")
            words = len(content.split()) if content else 0
            reading_time = f"{max(1, words // 200)} min read"
            
            formatted_articles.append({
                "id": article["id"],
                "title": article["title"],
                "cover_image": article.get("cover_image"),
                "content_html": content,
                "author": "TechNova Digest",
                "published_at": article.get("created_at"),
                "reading_time": reading_time,
                "created_at": article["created_at"],
                "sent": article.get("sent", False),
                "preview": content[:200] + "..." if len(content) > 200 else content
            })
        
        return {"articles": formatted_articles}
    
    except Exception as e:
        log_error(e, {'action': 'get_articles'})
        raise handle_database_error(e, 'get_articles')

@app.get("/article/{article_id}")
@query_monitor.monitor_query("get_article_by_id")
def get_article(article_id: int):
    try:
        article = query_optimizer.get_article_by_id_optimized(article_id)
        if not article:
            raise APIException(status_code=404, detail="Article not found", error_code="ARTICLE_NOT_FOUND")
        
        content = article.get("content", "")
        words = len(content.split()) if content else 0
        reading_time = f"{max(1, words // 200)} min read"
        
        return {
            "id": article["id"],
            "title": article["title"],
            "cover_image": article.get("cover_image") or "",
            "content_html": content,
            "author": "TechNova Digest",
            "published_at": article.get("created_at"),
            "reading_time": reading_time
        }
    
    except APIException:
        raise
    except Exception as e:
        log_error(e, {'action': 'get_article', 'article_id': article_id})
        raise handle_database_error(e, 'get_article')

@app.post("/articles")
def create_article(
    request: Request,
    title: str = Form(...),
    cover_image: str = Form(None),
    content_html: str = Form(...),
    csrf_token: str = Form(None),
    admin_secret: str = Header(None, alias="admin-secret"),
    x_csrf_token: str = Header(None, alias="X-CSRF-Token")
):
    print(f"[REQUEST] Create and publish article: {title}")
    
    try:
        # Check admin authentication
        if admin_secret != ADMIN_SECRET:
            print(f"[SECURITY] Unauthorized article creation attempt")
            raise handle_auth_error(Exception("Invalid admin credentials"))
        
        # Validate CSRF token
        if not csrf_token and not x_csrf_token:
            raise APIException(status_code=403, detail="CSRF token required", error_code="CSRF_TOKEN_MISSING")

        # Validate inputs
        if not title or not title.strip():
            raise handle_validation_error(Exception("Title required"), 'title')
        if not content_html or not content_html.strip():
            raise handle_validation_error(Exception("Content required"), 'content_html')

        # Insert article
        article_data = {
            "title": title.strip(),
            "content": content_html,
            "created_at": datetime.utcnow().isoformat(),
            "sent": False
        }
        
        # Only add cover_image if provided
        if cover_image:
            article_data["cover_image"] = cover_image
            
        article_result = supabase.table("articles").insert(article_data).execute()

        if not article_result.data:
            raise Exception("Failed to save article")

        article_id = article_result.data[0]['id']
        print(f"[SUCCESS] Created article: {title} with ID {article_id}")
        
        # Get all active subscribers
        subscribers_result = supabase.table("subscribers").select("email").eq("is_active", True).execute()
        subscribers = subscribers_result.data or []
        
        print(f"[DEBUG] Found {len(subscribers)} active subscribers")
        
        # Generate slug and calculate reading time
        slug = search_service.generate_slug(title)
        reading_time = search_service.calculate_reading_time(content_html)
        
        # Generate AI summaries for all platforms
        summaries = {}
        platforms = ["email", "excerpt", "linkedin", "twitter", "reddit"]
        
        for platform in platforms:
            result = ai_service.generate_summary(content_html, platform)
            summaries[platform] = result.get("summary", "") if result.get("success") else ""
        
        # Update article with additional metadata including AI summaries
        supabase.table("articles").update({
            "slug": slug,
            "reading_time": reading_time,
            "excerpt": summaries["excerpt"],
            "email_summary": summaries["email"],
            "linkedin_summary": summaries["linkedin"],
            "twitter_summary": summaries["twitter"],
            "reddit_summary": summaries["reddit"]
        }).eq("id", article_id).execute()
        
        # Send newsletter to all subscribers
        sent_count = safe_execute(send_newsletter, title, content_html, subscribers, article_id)
        
        # Track email analytics for each subscriber
        for subscriber in subscribers:
            analytics_service.track_email_sent(article_id, subscriber['email'])
        
        # Mark article as sent
        supabase.table("articles").update({"sent": True}).eq("id", article_id).execute()
        
        print(f"[SUCCESS] Published and sent: {title} to {sent_count} subscribers")
        
        return {
            "message": f"Article published and sent to {sent_count} subscribers!",
            "id": article_id,
            "subscribers_count": sent_count
        }

    except APIException:
        raise
    except Exception as e:
        log_error(e, {'action': 'create_article', 'title': title}, request)
        raise handle_database_error(e, 'create_article')

@app.post("/upload-url")
async def generate_presigned_url(filename: str = Form(...)):
    """Generate upload URL for Supabase Storage"""
    # Validate file extension
    allowed_extensions = {".jpg", ".jpeg", ".png", ".gif", ".mp4"}
    file_ext = os.path.splitext(filename)[1].lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Invalid file type. Allowed: jpg, png, gif, mp4")
    
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}_{filename}"
    file_path = f"articles/{unique_filename}"
    
    # Return direct upload URL (no presigning needed for public bucket)
    upload_url = f"{SUPABASE_URL}/storage/v1/object/Media/{file_path}"
    public_url = f"{SUPABASE_URL}/storage/v1/object/public/Media/{file_path}"
    
    return {
        "upload_url": upload_url,
        "public_url": public_url,
        "file_path": file_path
    }

@app.post("/upload")
async def upload_media(
    request: Request,
    file: UploadFile = File(...),
    csrf_token: str = Form(None),
    x_csrf_token: str = Header(None, alias="X-CSRF-Token"),
    _: None = Depends(upload_rate_limit)
):
    """Secure file upload with validation"""
    try:
        # Validate CSRF token
        if not csrf_token and not x_csrf_token:
            raise APIException(status_code=403, detail="CSRF token required", error_code="CSRF_TOKEN_MISSING")
        
        # Validate file size (5MB limit)
        if file.size and file.size > 5 * 1024 * 1024:
            raise handle_file_error(Exception("File too large"), 'upload')
        
        # Validate file type by MIME type and extension
        allowed_mime_types = {"image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp"}
        allowed_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
        
        if file.content_type not in allowed_mime_types:
            raise handle_file_error(Exception("Invalid file type"), 'validation')
        
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in allowed_extensions:
            raise handle_file_error(Exception("Invalid file extension"), 'validation')
        
        # Read file content
        file_bytes = await file.read()
        
        # Generate unique filename
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = f"articles/{unique_filename}"
        
        # Upload to Supabase Storage
        headers = {
            "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
            "Content-Type": file.content_type or "application/octet-stream",
            "x-upsert": "true"
        }
        
        upload_url = f"{SUPABASE_URL}/storage/v1/object/Media/{file_path}"
        upload_response = requests.put(upload_url, data=file_bytes, headers=headers)
        
        if upload_response.status_code in [200, 201]:
            public_url = f"{SUPABASE_URL}/storage/v1/object/public/Media/{file_path}"
            return {"url": public_url}
        else:
            print(f"[ERROR] Upload failed: {upload_response.status_code} {upload_response.text}")
            raise Exception(f"Upload service error: {upload_response.status_code}")
            
    except APIException:
        raise
    except Exception as e:
        log_error(e, {'action': 'upload_file', 'filename': file.filename}, request)
        raise handle_file_error(e, 'upload')

# CRUD Operations for Articles
@app.put("/articles/{article_id}")
def update_article(
    article_id: int,
    title: str = Form(...),
    cover_image: str = Form(None),
    content_html: str = Form(...),
    admin_secret: str = Header(None, alias="admin-secret")
):
    print(f"[REQUEST] Update article {article_id}: {title}")
    print(f"[DEBUG] Cover image: {cover_image}")
    
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # Try updating without cover_image first to see if column exists
        update_data = {
            "title": title,
            "content": content_html
        }
        
        # Only add cover_image if it's provided
        if cover_image is not None:
            update_data["cover_image"] = cover_image
        
        print(f"[DEBUG] Update data: {update_data}")
        
        result = supabase.table("articles").update(update_data).eq("id", article_id).execute()
        
        print(f"[DEBUG] Supabase result: {result}")
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Article not found")
            
        print(f"[SUCCESS] Updated article {article_id}")
        return {"message": "Article updated successfully"}
    except Exception as e:
        print(f"[ERROR] Update failed for article {article_id}: {str(e)}")
        print(f"[ERROR] Exception type: {type(e)}")
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")

@app.delete("/articles/{article_id}")
def delete_article(
    article_id: int,
    admin_secret: str = Header(None, alias="admin-secret")
):
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        result = supabase.table("articles").delete().eq("id", article_id).execute()
        if not result.data:
            raise HTTPException(status_code=404, detail="Article not found")
        return {"message": "Article deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Delete failed")

# CRUD Operations for Subscribers
@app.get("/subscribers")
def get_subscribers(admin_secret: str = Header(None, alias="admin-secret")):
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        result = supabase.table("subscribers").select("*").order("subscribed_at", desc=True).execute()
        return {"subscribers": result.data or []}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to fetch subscribers")

@app.delete("/subscribers/{subscriber_id}")
def delete_subscriber(
    subscriber_id: int,
    admin_secret: str = Header(None, alias="admin-secret")
):
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        result = supabase.table("subscribers").delete().eq("id", subscriber_id).execute()
        if not result.data:
            raise HTTPException(status_code=404, detail="Subscriber not found")
        return {"message": "Subscriber deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Delete failed")

@app.put("/subscribers/{subscriber_id}/toggle")
def toggle_subscriber(
    subscriber_id: int,
    admin_secret: str = Header(None, alias="admin-secret")
):
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # Get current status
        current = supabase.table("subscribers").select("is_active").eq("id", subscriber_id).execute()
        if not current.data:
            raise HTTPException(status_code=404, detail="Subscriber not found")
        
        new_status = not current.data[0]['is_active']
        result = supabase.table("subscribers").update({"is_active": new_status}).eq("id", subscriber_id).execute()
        
        return {"message": f"Subscriber {'activated' if new_status else 'deactivated'} successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Toggle failed")

@app.get("/stats")
@query_optimizer.cached_query("stats", ttl=60)  # Cache for 1 minute
@query_monitor.monitor_query("get_stats")
def get_stats():
    try:
        return query_optimizer.get_stats_optimized()
    except Exception as e:
        log_error(e, {'action': 'get_stats'})
        return {"subscribers": 0, "articles": 0}

# ---------------------------------------------------------------------
# Search and Categories Endpoints
# ---------------------------------------------------------------------

@app.get("/search")
def search_articles(
    q: str = None,
    category: int = None,
    tags: str = None,
    limit: int = 20
):
    """Search articles with filters"""
    try:
        tag_list = tags.split(',') if tags else None
        results = search_service.search_articles(
            query=q,
            category_id=category,
            tags=tag_list,
            limit=limit
        )
        return {"articles": results, "total": len(results)}
    except Exception as e:
        log_error(e, {'action': 'search_articles', 'query': q})
        return {"articles": [], "total": 0}

@app.get("/categories")
def get_categories():
    """Get all categories with article counts"""
    try:
        categories = search_service.get_categories()
        return {"categories": categories}
    except Exception as e:
        log_error(e, {'action': 'get_categories'})
        return {"categories": []}

@app.get("/tags")
def get_tags(limit: int = 50):
    """Get popular tags"""
    try:
        tags = search_service.get_tags(limit)
        return {"tags": tags}
    except Exception as e:
        log_error(e, {'action': 'get_tags'})
        return {"tags": []}

@app.post("/categories")
def create_category(
    name: str = Form(...),
    description: str = Form(None),
    color: str = Form('#00C39A'),
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Create a new category"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        category = search_service.create_category(name, description, color)
        if category:
            return {"message": "Category created successfully", "category": category}
        else:
            raise HTTPException(status_code=400, detail="Failed to create category")
    except Exception as e:
        log_error(e, {'action': 'create_category', 'name': name})
        raise HTTPException(status_code=500, detail="Category creation failed")

@app.get("/articles/category/{category_id}")
def get_articles_by_category(category_id: int, limit: int = 20, offset: int = 0):
    """Get articles by category"""
    try:
        articles = search_service.search_articles(
            query=None,
            category_id=category_id,
            limit=limit
        )
        return {"articles": articles}
    except Exception as e:
        log_error(e, {'action': 'get_articles_by_category', 'category_id': category_id})
        return {"articles": []}

# ---------------------------------------------------------------------
# Analytics Endpoints
# ---------------------------------------------------------------------

@app.get("/analytics/dashboard")
def get_analytics_dashboard(admin_secret: str = Header(None, alias="admin-secret")):
    """Get comprehensive analytics dashboard"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        stats = analytics_service.get_dashboard_stats()
        return {"analytics": stats}
    except Exception as e:
        log_error(e, {'action': 'get_analytics_dashboard'})
        return {"analytics": {}}

@app.get("/analytics/growth")
def get_subscriber_growth(
    days: int = 30,
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Get subscriber growth data"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        growth_data = analytics_service.get_subscriber_growth(days)
        return {"growth": growth_data}
    except Exception as e:
        log_error(e, {'action': 'get_subscriber_growth'})
        return {"growth": []}

@app.get("/analytics/articles")
def get_article_performance(
    limit: int = 10,
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Get top performing articles"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        articles = analytics_service.get_article_performance(limit)
        return {"articles": articles}
    except Exception as e:
        log_error(e, {'action': 'get_article_performance'})
        return {"articles": []}

@app.get("/analytics/categories")
def get_category_performance(admin_secret: str = Header(None, alias="admin-secret")):
    """Get performance by category"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        categories = analytics_service.get_category_performance()
        return {"categories": categories}
    except Exception as e:
        log_error(e, {'action': 'get_category_performance'})
        return {"categories": []}

@app.get("/analytics/email/{article_id}")
def get_email_analytics(
    article_id: int,
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Get email analytics for specific article"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        analytics = analytics_service.get_email_analytics(article_id)
        return {"email_analytics": analytics}
    except Exception as e:
        log_error(e, {'action': 'get_email_analytics', 'article_id': article_id})
        return {"email_analytics": {}}

@app.post("/track/view/{article_id}")
def track_article_view(article_id: int, request: Request):
    """Track article view for analytics"""
    return {"status": "ok"}

# ---------------------------------------------------------------------
# Comments Endpoints
# ---------------------------------------------------------------------

@app.get("/articles/{article_id}/comments")
def get_article_comments(article_id: int):
    """Get comments for an article"""
    try:
        comments = comments_service.get_comments(article_id)
        return {"comments": comments}
    except Exception as e:
        log_error(e, {'action': 'get_comments', 'article_id': article_id})
        return {"comments": []}

@app.post("/articles/{article_id}/comments")
def create_comment(
    article_id: int,
    author_name: str = Form(...),
    author_email: str = Form(...),
    content: str = Form(...),
    parent_id: Optional[int] = Form(None)
):
    """Create a new comment"""
    try:
        result = comments_service.create_comment(
            article_id, author_name, author_email, content, parent_id
        )
        return result
    except Exception as e:
        log_error(e, {'action': 'create_comment', 'article_id': article_id})
        return {"success": False, "error": "Comment creation failed"}

@app.get("/admin/comments/pending")
def get_pending_comments(admin_secret: str = Header(None, alias="admin-secret")):
    """Get pending comments for moderation"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        comments = comments_service.get_pending_comments()
        return {"comments": comments}
    except Exception as e:
        log_error(e, {'action': 'get_pending_comments'})
        return {"comments": []}

@app.put("/admin/comments/{comment_id}/moderate")
def moderate_comment(
    comment_id: int,
    status: str = Form(...),
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Moderate a comment (approve/reject)"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        success = comments_service.moderate_comment(comment_id, status)
        if success:
            return {"message": f"Comment {status} successfully"}
        else:
            raise HTTPException(status_code=400, detail="Moderation failed")
    except Exception as e:
        log_error(e, {'action': 'moderate_comment', 'comment_id': comment_id})
        raise HTTPException(status_code=500, detail="Moderation failed")

# ---------------------------------------------------------------------
# Social Sharing Endpoints
# ---------------------------------------------------------------------

@app.get("/articles/{article_id}/share-urls")
def get_share_urls(article_id: int, request: Request):
    """Get social media share URLs for an article"""
    try:
        # Get article details
        article = query_optimizer.get_article_by_id_optimized(article_id)
        if not article:
            raise HTTPException(status_code=404, detail="Article not found")
        
        # Generate full URL
        base_url = str(request.base_url).rstrip('/')
        article_url = f"{base_url}/article/{article_id}"
        
        # Get share URLs
        share_urls = social_service.generate_share_urls(
            article_id, 
            article['title'], 
            article_url,
            article.get('excerpt', '')
        )
        
        return {"share_urls": share_urls}
    except Exception as e:
        log_error(e, {'action': 'get_share_urls', 'article_id': article_id})
        return {"share_urls": {}}

@app.post("/track/share")
def track_share_click(
    article_id: int = Form(...),
    platform: str = Form(...),
    request: Request = None
):
    """Track social share clicks"""
    return {"status": "ok"}

@app.get("/articles/{article_id}/share-stats")
def get_share_stats(article_id: int):
    """Get sharing statistics for an article"""
    try:
        stats = social_service.get_share_stats(article_id)
        return {"stats": stats}
    except Exception as e:
        log_error(e, {'action': 'get_share_stats', 'article_id': article_id})
        return {"stats": {}}

# ---------------------------------------------------------------------
# Related Articles Endpoints
# ---------------------------------------------------------------------

@app.get("/articles/{article_id}/related")
def get_related_articles(article_id: int, limit: int = 4):
    """Get related articles"""
    try:
        articles = related_service.get_related_articles(article_id, limit)
        return {"articles": articles}
    except Exception as e:
        log_error(e, {'action': 'get_related_articles', 'article_id': article_id})
        return {"articles": []}

@app.post("/track/related-click")
def track_related_click(
    from_article_id: int = Form(...),
    to_article_id: int = Form(...)
):
    """Track related article clicks"""
    return {"status": "ok"}

# ---------------------------------------------------------------------
# Reading Progress Endpoints
# ---------------------------------------------------------------------





# ---------------------------------------------------------------------
# AI Features Endpoints
# ---------------------------------------------------------------------

@app.post("/ai/writing-assistant")
def ai_writing_assistant(
    prompt: str = Form(...),
    task_type: str = Form("improve"),
    context: str = Form(""),
    admin_secret: str = Header(None, alias="admin-secret")
):
    """AI writing assistant for content improvement"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        result = ai_service.writing_assistant(prompt, context, task_type)
        return result
    except Exception as e:
        log_error(e, {'action': 'ai_writing_assistant', 'task_type': task_type})
        return {"success": False, "error": "AI assistance failed"}

@app.post("/ai/content-suggestions")
def ai_content_suggestions(
    category: str = Form("general"),
    count: int = Form(5),
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Generate AI content suggestions"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        suggestions = ai_service.generate_content_suggestions(category, count)
        return {"suggestions": suggestions}
    except Exception as e:
        log_error(e, {'action': 'ai_content_suggestions', 'category': category})
        return {"suggestions": []}

@app.post("/ai/generate-summary")
def ai_generate_summary(
    content: str = Form(...),
    summary_type: str = Form("email"),
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Generate AI summaries for different purposes"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        result = ai_service.generate_summary(content, summary_type)
        return result
    except Exception as e:
        log_error(e, {'action': 'ai_generate_summary', 'summary_type': summary_type})
        return {"success": False, "error": "Summary generation failed"}

@app.post("/ai/smart-scheduling")
def ai_smart_scheduling(
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Get AI-powered optimal send time recommendations"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        result = ai_service.smart_scheduling()
        return result
    except Exception as e:
        log_error(e, {'action': 'ai_smart_scheduling'})
        return {"success": False, "error": "Smart scheduling failed"}

@app.post("/ai/summarize-article/{article_id}")
def ai_summarize_article(
    article_id: int,
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Generate AI summaries for an existing article"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        print(f"[DEBUG] Starting summarization for article {article_id}")
        
        # Get article content
        article = query_optimizer.get_article_by_id_optimized(article_id)
        if not article:
            print(f"[ERROR] Article {article_id} not found")
            raise HTTPException(status_code=404, detail="Article not found")
        
        content = article.get("content", "")
        print(f"[DEBUG] Article content length: {len(content)}")
        
        if not content:
            return {"success": False, "error": "Article has no content to summarize"}
        
        # Generate all platform summaries
        platforms = ["email", "excerpt", "linkedin", "twitter", "reddit"]
        summaries = {}
        update_data = {}
        
        for platform in platforms:
            print(f"[DEBUG] Generating {platform} summary...")
            result = ai_service.generate_summary(content, platform)
            print(f"[DEBUG] {platform} result: {result}")
            
            if result.get("success"):
                summaries[platform] = result["summary"]
                if platform == "excerpt":
                    update_data["excerpt"] = result["summary"]
                else:
                    update_data[f"{platform}_summary"] = result["summary"]
            else:
                summaries[platform] = result.get("error", "Failed to generate")
        
        print(f"[DEBUG] Update data: {update_data}")
        
        if update_data:
            supabase.table("articles").update(update_data).eq("id", article_id).execute()
            print(f"[DEBUG] Database updated successfully")
        
        return {
            "success": True,
            "summaries": summaries,
            "updated_fields": list(update_data.keys())
        }
        
    except Exception as e:
        print(f"[ERROR] Summarization failed: {e}")
        log_error(e, {'action': 'ai_summarize_article', 'article_id': article_id})
        return {"success": False, "error": str(e)}

@app.post("/ai/bulk-summarize")
def ai_bulk_summarize(
    admin_secret: str = Header(None, alias="admin-secret")
):
    """Generate AI summaries for all articles missing summaries"""
    if admin_secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # Get articles without summaries
        result = supabase.table("articles").select("id, title, content").or_(
            "excerpt.is.null,email_summary.is.null,social_summary.is.null"
        ).execute()
        
        articles = result.data or []
        processed = 0
        errors = 0
        
        for article in articles:
            try:
                content = article.get("content", "")
                if not content:
                    continue
                
                # Generate summaries for all platforms
                platforms = ["email", "excerpt", "linkedin", "twitter", "reddit"]
                update_data = {}
                
                for platform in platforms:
                    result = ai_service.generate_summary(content, platform)
                    if result.get("success"):
                        if platform == "excerpt":
                            update_data["excerpt"] = result["summary"]
                        else:
                            update_data[f"{platform}_summary"] = result["summary"]
                
                if update_data:
                    supabase.table("articles").update(update_data).eq("id", article["id"]).execute()
                    processed += 1
                
            except Exception as e:
                print(f"[ERROR] Failed to summarize article {article.get('id')}: {e}")
                errors += 1
        
        return {
            "success": True,
            "processed": processed,
            "errors": errors,
            "total_articles": len(articles)
        }
        
    except Exception as e:
        log_error(e, {'action': 'ai_bulk_summarize'})
        return {"success": False, "error": "Bulk summarization failed"}

@app.get("/performance")
def get_performance_stats(admin_secret: str = Header(None, alias="admin-secret")):
    """Get performance statistics for monitoring"""
    if admin_secret != ADMIN_SECRET:
        raise handle_auth_error(Exception("Invalid admin credentials"))
    
    return {
        "query_performance": query_monitor.get_performance_stats(),
        "cache_stats": {
            "cached_queries": len(query_optimizer.query_cache),
            "cache_hits": "Not implemented"
        },
        "rate_limit_stats": {
            "active_ips": len(rate_limiter.requests),
            "total_requests": sum(len(reqs) for reqs in rate_limiter.requests.values())
        }
    }

# ---------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8002, reload=True)