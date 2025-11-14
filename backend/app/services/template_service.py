"""
Template Service - Jinja2 Email Template Rendering

This service handles rendering email templates using Jinja2.
Provides HTML and plain text email generation with custom filters,
template inheritance, caching, and security features.

Features:
- Jinja2 template engine with FileSystemLoader
- Auto-escaping for XSS prevention
- Custom filters (date_format, currency, phone_format)
- Template inheritance (base templates with blocks)
- Template caching for performance
- Preview mode with sample data generation
- Comprehensive error handling
"""

import os
import re
from typing import Dict, Any, Tuple, List, Optional
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path

from jinja2 import (
    Environment,
    FileSystemLoader,
    select_autoescape,
    TemplateNotFound,
    TemplateSyntaxError,
    UndefinedError,
    StrictUndefined
)
from jinja2.exceptions import TemplateError
from faker import Faker


class TemplateService:
    """
    Service for rendering email templates using Jinja2

    Attributes:
        env: Jinja2 Environment instance
        template_dir: Path to email templates directory
        _cache: Dictionary to cache compiled templates
        fake: Faker instance for sample data generation
    """

    def __init__(self, template_dir: Optional[str] = None):
        """
        Initialize TemplateService with Jinja2 environment

        Args:
            template_dir: Custom template directory path (optional)
        """
        # Set template directory (default: app/templates/emails/)
        if template_dir is None:
            base_path = Path(__file__).parent.parent
            template_dir = str(base_path / 'templates' / 'emails')

        self.template_dir = template_dir

        # Create Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'htm', 'xml']),
            undefined=StrictUndefined,  # Raise error on undefined variables
            trim_blocks=True,
            lstrip_blocks=True,
            enable_async=True  # Enable async template rendering
        )

        # Register custom filters
        self.env.filters['date_format'] = self._filter_date_format
        self.env.filters['currency'] = self._filter_currency
        self.env.filters['phone_format'] = self._filter_phone_format

        # Template cache
        self._cache: Dict[str, Any] = {}

        # Faker for sample data generation
        self.fake = Faker()

        # Ensure template directory exists
        os.makedirs(template_dir, exist_ok=True)

    # ============ Template Rendering Methods ============

    async def render_template(
        self,
        template_name: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Render a single template with given context

        Args:
            template_name: Name of template file (e.g., 'test_simple.html')
            context: Dictionary of variables for template

        Returns:
            Rendered HTML string

        Raises:
            TemplateNotFound: If template file doesn't exist
            TemplateSyntaxError: If template has invalid syntax
            UndefinedError: If required variable is missing from context
        """
        try:
            # Load template (uses cache if available)
            template = self.env.get_template(template_name)

            # Render template asynchronously
            result = await template.render_async(context)

            return result

        except TemplateNotFound as e:
            raise TemplateNotFound(f"Template not found: {template_name}")
        except TemplateSyntaxError as e:
            raise TemplateSyntaxError(
                f"Syntax error in template {template_name}: {e.message}",
                e.lineno,
                e.name,
                e.filename
            )
        except UndefinedError as e:
            # Extract variable name from error message
            raise UndefinedError(f"Undefined variable in template: {str(e)}")

    async def render_email_template(
        self,
        template_id: str,
        context: Dict[str, Any]
    ) -> Tuple[str, str]:
        """
        Render complete email template (HTML + plain text)

        Args:
            template_id: Template identifier (e.g., 'license_expiration/30_days')
            context: Template variables

        Returns:
            Tuple of (html_body, text_body)

        Example:
            >>> html, text = await service.render_email_template(
            ...     'license_expiration/30_days',
            ...     {'first_name': 'John', 'days_remaining': 30}
            ... )
        """
        # Render HTML version
        html_template_name = f"{template_id}.html"
        html_body = await self.render_template(html_template_name, context)

        # Generate plain text version (strip HTML tags)
        text_body = self._html_to_text(html_body)

        return html_body, text_body

    # ============ Template Validation ============

    async def validate_template(self, template_content: str) -> List[str]:
        """
        Validate template syntax without rendering

        Args:
            template_content: Raw template string

        Returns:
            List of error messages (empty if valid)

        Raises:
            TemplateSyntaxError: If template has syntax errors
        """
        errors = []

        try:
            # Try to compile template
            self.env.from_string(template_content)
        except TemplateSyntaxError as e:
            errors.append(f"Line {e.lineno}: {e.message}")
            raise e
        except TemplateError as e:
            errors.append(str(e))

        return errors

    # ============ Preview Mode ============

    async def preview_template(
        self,
        template_id: str
    ) -> Tuple[str, str]:
        """
        Generate template preview with realistic sample data

        Args:
            template_id: Template identifier

        Returns:
            Tuple of (html_preview, text_preview) with sample data

        Example:
            >>> html, text = await service.preview_template('license_expiration/30_days')
        """
        # Generate sample context data
        context = self._generate_sample_data(template_id)

        # Add preview marker
        context['is_preview'] = True
        context['preview_notice'] = '***PREVIEW MODE - SAMPLE DATA***'

        # Render with sample data
        html_body, text_body = await self.render_email_template(template_id, context)

        # Add preview header to HTML
        html_with_notice = f"""
        <div style="background: #fff3cd; border: 2px solid #ffc107; padding: 10px; margin-bottom: 20px; text-align: center;">
            <strong>PREVIEW MODE - This email contains sample data for demonstration purposes</strong>
        </div>
        {html_body}
        """

        # Add preview header to text
        text_with_notice = f"""
{'=' * 70}
PREVIEW MODE - SAMPLE DATA
{'=' * 70}

{text_body}
        """

        return html_with_notice.strip(), text_with_notice.strip()

    def _generate_sample_data(self, template_id: str) -> Dict[str, Any]:
        """
        Generate realistic sample data for template preview

        Args:
            template_id: Template identifier

        Returns:
            Dictionary of sample template variables
        """
        # Base sample data
        sample_data = {
            'first_name': self.fake.first_name(),
            'last_name': self.fake.last_name(),
            'email': self.fake.email(),
            'phone': self.fake.phone_number()[:10],  # 10 digits
            'license_type': self.fake.random_element([
                'Medical License',
                'Nursing License',
                'NP License',
                'DEA License'
            ]),
            'state': self.fake.state_abbr(),
            'expiration_date': self.fake.future_date(end_date='+90d').isoformat(),
            'renewal_url': f'https://credentialmate.com/renew/{self.fake.uuid4()}',
            'support_url': 'https://credentialmate.com/support',
            'cme_hours_required': 50,
            'cme_hours_completed': self.fake.random_int(min=0, max=50)
        }

        # Add template-specific data based on template_id
        if 'license_expiration' in template_id:
            if '90_days' in template_id:
                sample_data['days_remaining'] = 90
            elif '60_days' in template_id:
                sample_data['days_remaining'] = 60
            elif '30_days' in template_id:
                sample_data['days_remaining'] = 30
            elif '14_days' in template_id:
                sample_data['days_remaining'] = 14
            elif '7_days' in template_id:
                sample_data['days_remaining'] = 7

        if 'cme_deadline' in template_id:
            sample_data['cme_deadline_date'] = self.fake.future_date(end_date='+90d').isoformat()
            sample_data['cme_hours_needed'] = sample_data['cme_hours_required'] - sample_data['cme_hours_completed']

        return sample_data

    # ============ Custom Jinja2 Filters ============

    def _filter_date_format(self, value: Any, format: str = '%m/%d/%Y') -> str:
        """
        Custom filter to format dates

        Args:
            value: Date string, datetime, or date object
            format: strftime format string

        Returns:
            Formatted date string

        Usage in template:
            {{ expiration_date|date_format }}
            {{ expiration_date|date_format('%B %d, %Y') }}
        """
        if isinstance(value, str):
            # Parse ISO date string
            try:
                value = datetime.fromisoformat(value.replace('Z', '+00:00'))
            except ValueError:
                # Try common date formats
                for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y']:
                    try:
                        value = datetime.strptime(value, fmt)
                        break
                    except ValueError:
                        continue

        if isinstance(value, date) and not isinstance(value, datetime):
            value = datetime.combine(value, datetime.min.time())

        if isinstance(value, datetime):
            return value.strftime(format)

        return str(value)

    def _filter_currency(self, value: Any) -> str:
        """
        Custom filter to format currency (USD)

        Args:
            value: Numeric value (int, float, Decimal)

        Returns:
            Formatted currency string ($1,234.56)

        Usage in template:
            {{ renewal_fee|currency }}
        """
        if isinstance(value, (int, float, Decimal)):
            return f"${value:,.2f}"

        try:
            return f"${float(value):,.2f}"
        except (ValueError, TypeError):
            return str(value)

    def _filter_phone_format(self, value: Any) -> str:
        """
        Custom filter to format phone numbers

        Args:
            value: Phone number (string or int)

        Returns:
            Formatted phone number (XXX) XXX-XXXX

        Usage in template:
            {{ support_phone|phone_format }}
        """
        # Convert to string and remove non-digits
        phone_str = re.sub(r'\D', '', str(value))

        # Handle 10-digit numbers
        if len(phone_str) == 10:
            return f"({phone_str[:3]}) {phone_str[3:6]}-{phone_str[6:]}"

        # Handle 11-digit numbers (with country code)
        if len(phone_str) == 11 and phone_str[0] == '1':
            phone_str = phone_str[1:]  # Remove leading 1
            return f"({phone_str[:3]}) {phone_str[3:6]}-{phone_str[6:]}"

        # Return as-is if format is unexpected
        return str(value)

    # ============ Helper Methods ============

    def _html_to_text(self, html: str) -> str:
        """
        Convert HTML to plain text for email text version

        Args:
            html: HTML string

        Returns:
            Plain text version (no HTML tags)
        """
        # Remove <script> and <style> tags with their content
        text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)

        # Remove HTML comments
        text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)

        # Convert <br> and <p> to newlines
        text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'</p>', '\n\n', text, flags=re.IGNORECASE)

        # Convert <li> to bullet points
        text = re.sub(r'<li[^>]*>', '\n• ', text, flags=re.IGNORECASE)

        # Remove all other HTML tags
        text = re.sub(r'<[^>]+>', '', text)

        # Decode HTML entities
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&amp;', '&')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")

        # Clean up whitespace
        lines = [line.strip() for line in text.split('\n')]
        text = '\n'.join(line for line in lines if line)

        return text.strip()


# Singleton instance (optional, for convenience)
_template_service = None


def get_template_service() -> TemplateService:
    """
    Get singleton instance of TemplateService

    Returns:
        TemplateService instance
    """
    global _template_service
    if _template_service is None:
        _template_service = TemplateService()
    return _template_service
