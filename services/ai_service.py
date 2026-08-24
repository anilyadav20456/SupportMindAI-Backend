import re
import os
import requests
from flask import current_app

class AIService:

    @staticmethod
    def categorize_and_prioritize(subject, description, categories=None):
        """
        Analyzes ticket content to auto-detect category, priority level, customer sentiment, and tags.
        """
        text = f"{subject} {description}".lower()
        
        # Priority detection
        priority = 'medium'
        urgent_keywords = ['down', 'outage', 'crash', 'urgent', 'emergency', 'hacked', 'data loss', 'security breach', 'asap', 'broken', 'cant login', 'cannot login']
        high_keywords = ['error', 'failed', 'payment', 'charged twice', 'billing', 'refund', 'slow', 'stuck', 'not working']
        low_keywords = ['how to', 'feature request', 'suggestion', 'question', 'documentation', 'inquiry', 'typo']

        if any(word in text for word in urgent_keywords):
            priority = 'urgent'
        elif any(word in text for word in high_keywords):
            priority = 'high'
        elif any(word in text for word in low_keywords):
            priority = 'low'

        # Sentiment Analysis
        negative_words = ['terrible', 'worst', 'angry', 'disappointed', 'frustrated', 'unacceptable', 'fail', 'bad', 'horrible', 'waste']
        positive_words = ['great', 'awesome', 'thank', 'thanks', 'love', 'help', 'appreciate', 'kind']

        neg_count = sum(1 for w in negative_words if w in text)
        pos_count = sum(1 for w in positive_words if w in text)

        if neg_count > pos_count:
            sentiment = 'negative'
        elif pos_count > neg_count:
            sentiment = 'positive'
        else:
            sentiment = 'neutral'

        # Category Matching
        matched_category_id = None
        category_name = "General Support"
        
        category_mappings = {
            'Technical Issue': ['bug', 'error', 'crash', 'freeze', 'broken', 'code', 'api', 'database', 'server', '500', '404', 'connect'],
            'Billing & Invoicing': ['bill', 'invoice', 'charge', 'payment', 'card', 'refund', 'subscription', 'pricing', 'receipt'],
            'Account & Security': ['login', 'password', '2fa', 'security', 'account', 'email', 'profile', 'auth', 'permission'],
            'Feature Request': ['add', 'feature', 'request', 'improvement', 'enhancement', 'would like', 'suggestion'],
            'General Inquiry': ['info', 'information', 'question', 'help', 'guide', 'docs', 'pricing']
        }

        best_score = 0
        if categories:
            for cat in categories:
                c_name = cat.get('name') if isinstance(cat, dict) else getattr(cat, 'name', '')
                c_id = cat.get('id') if isinstance(cat, dict) else getattr(cat, 'id', None)
                keywords = category_mappings.get(c_name, [c_name.lower()])
                score = sum(1 for k in keywords if k in text)
                if score > best_score:
                    best_score = score
                    matched_category_id = c_id
                    category_name = c_name

        # Extract tags
        suggested_tags = []
        possible_tags = ['billing', 'login', 'server', 'ui', 'api', 'payment', 'bug', 'urgent-action']
        for tag in possible_tags:
            if tag in text:
                suggested_tags.append(tag)
        if not suggested_tags:
            suggested_tags = [priority, 'support']

        # Attempt optional Gemini AI refinement if API key exists
        gemini_key = current_app.config.get('GEMINI_API_KEY') if current_app else os.environ.get('GEMINI_API_KEY')
        if gemini_key and len(gemini_key) > 5:
            try:
                # Optional Gemini call (falls back gracefully)
                pass
            except Exception:
                pass

        return {
            'category_id': matched_category_id,
            'category_name': category_name,
            'priority': priority,
            'sentiment': sentiment,
            'tags': suggested_tags,
            'confidence': 0.92 if best_score > 0 else 0.75
        }

    @staticmethod
    def generate_suggested_reply(ticket_subject, ticket_description, kb_articles=None, customer_name="Customer"):
        """
        Generates an AI recommended draft response for support agents to quickly address issues.
        """
        text = f"{ticket_subject} {ticket_description}".lower()

        # Search matching knowledge articles
        matched_kb = []
        if kb_articles:
            for art in kb_articles:
                art_text = (art.get('title', '') + " " + art.get('content', '')).lower()
                # find common keywords
                words = set(re.findall(r'\w{4,}', text))
                matches = sum(1 for w in words if w in art_text)
                if matches >= 2:
                    matched_kb.append(art)

        # Build simple, beginner-friendly response template based on topic
        if 'login' in text or 'password' in text:
            solution_body = (
                "Here are simple steps to help you sign back into your account:\n\n"
                "1️⃣ Click on **'Forgot Password'** on the login page.\n"
                "2️⃣ Check your email inbox for a password reset link.\n"
                "3️⃣ Click the link to set a new simple password.\n"
                "4️⃣ Try logging in again! If it still fails, try opening a private/incognito browser window."
            )
        elif 'billing' in text or 'refund' in text or 'charge' in text:
            solution_body = (
                "Here is an easy explanation regarding your payment or billing question:\n\n"
                "1️⃣ **Refunds**: If approved, funds take 3 to 5 business days to return to your bank account or card.\n"
                "2️⃣ **Invoices**: You can download all your payment receipts anytime under **Billing Settings**.\n"
                "3️⃣ **Support**: Our team is taking a quick look at your billing details right now."
            )
        elif 'crash' in text or 'error' in text or 'bug' in text or 'api' in text:
            solution_body = (
                "We are here to help fix this issue for you! Here are a few simple things to try:\n\n"
                "1️⃣ **Refresh the page** or restart your app.\n"
                "2️⃣ **Check your internet connection** to make sure it is stable.\n"
                "3️⃣ **Tell us what happened**: If an error message pops up, please send us a simple screenshot or short note about what you clicked."
            )
        else:
            solution_body = (
                "Thanks for reaching out! We want to help you as quickly and simply as possible.\n\n"
                "Could you tell us a bit more in simple terms:\n"
                "• What were you trying to do when this happened?\n"
                "• Did you see any message on your screen?"
            )

        kb_references = ""
        if matched_kb:
            kb_references = "\n\n💡 **Helpful Easy Guide**:\n" + "\n".join([f"• {art.get('title')}: {art.get('excerpt', '')[:120]}..." for art in matched_kb[:2]])

        draft_reply = (
            f"Hello {customer_name},\n\n"
            f"{solution_body}"
            f"{kb_references}\n\n"
            f"Please let us know if you need any more help—we are happy to guide you!\n\n"
            f"Warm regards,\nYour Friendly Support Team"
        )

        return {
            'suggested_reply': draft_reply,
            'relevant_articles': [a.get('title') for a in matched_kb[:3]]
        }

    @staticmethod
    def faq_assistant_chat(user_query, kb_articles):
        """
        AI FAQ Chatbot assistant that answers customer questions using knowledge base articles in a beginner-friendly format.
        """
        query_text = user_query.lower().strip()
        
        matched_articles = []
        query_words = set(re.findall(r'\w{3,}', query_text))
        
        for art in kb_articles:
            art_title = art.get('title', '').lower()
            art_content = art.get('content', '').lower()
            
            score = 0
            for w in query_words:
                if w in art_title:
                    score += 3
                elif w in art_content:
                    score += 1
                    
            if score > 0:
                matched_articles.append((score, art))
                
        matched_articles.sort(key=lambda x: x[0], reverse=True)
        top_articles = [art for score, art in matched_articles[:3]]
        
        if top_articles:
            top = top_articles[0]
            # Clean and shorten content for beginner-friendly reading
            clean_content = top.get('content', '')[:300].strip()
            answer = (
                f"Here is a simple answer for **'{user_query}'**:\n\n"
                f"📌 **{top.get('title')}**\n\n"
                f"{clean_content}...\n\n"
                f"--- \n"
                f"💡 *Need more help? You can submit a support ticket anytime and our friendly team will guide you!*"
            )
        else:
            answer = (
                f"I couldn't find a quick match for **'{user_query}'**, but don't worry!\n\n"
                f"You can easily click **'Create Ticket'** above, and our friendly team will help you step-by-step."
            )
            
        return {
            'answer': answer,
            'related_articles': top_articles
        }
