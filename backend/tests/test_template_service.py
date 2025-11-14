"""
Test Template Service - TDD RED Phase

This module tests the Template Service for rendering email templates using Jinja2.
All tests are written BEFORE implementation (RED phase) and should initially FAIL.

Test Coverage:
- Basic template rendering
- Variable substitution
- Jinja2 loops and conditionals
- Template inheritance
- Error handling (missing templates, syntax errors)
- Security (XSS escaping)
- Custom filters (date_format, currency, phone_format)
- Template caching
- Preview mode with sample data
"""

import pytest
import os
import tempfile
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, mock_open
from jinja2 import TemplateNotFound, TemplateSyntaxError, UndefinedError


# Test fixtures
@pytest.fixture
def temp_template_dir():
    """Create temporary directory for test templates"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def template_service(temp_template_dir):
    """
    Fixture to create TemplateService instance with temp directory
    """
    from app.services.template_service import TemplateService
    return TemplateService(template_dir=temp_template_dir)


@pytest.fixture
def sample_template_context():
    """
    Sample context data for template rendering
    """
    return {
        'first_name': 'John',
        'last_name': 'Doe',
        'license_type': 'Medical License',
        'state': 'Texas',
        'expiration_date': '2025-12-31',
        'days_remaining': 30,
        'renewal_url': 'https://credentialmate.com/renew/12345',
        'cme_hours_required': 50,
        'cme_hours_completed': 35,
        'support_url': 'https://credentialmate.com/support'
    }


def create_test_template(template_dir: str, template_name: str, content: str):
    """Helper to create test template files"""
    template_path = Path(template_dir) / template_name
    template_path.parent.mkdir(parents=True, exist_ok=True)
    template_path.write_text(content)


class TestBasicTemplateRendering:
    """
    Test basic template rendering functionality
    """

    @pytest.mark.asyncio
    async def test_render_simple_template(self, template_service, temp_template_dir):
        """
        Test rendering a simple template without variables

        Expected behavior:
        - Template service loads template from file system
        - Returns rendered HTML string
        - No variable substitution needed
        """
        template_content = "<h1>Welcome to CredentialMate</h1>"
        create_test_template(temp_template_dir, 'test_simple.html', template_content)

        result = await template_service.render_template(
            template_name='test_simple.html',
            context={}
        )

        assert isinstance(result, str)
        assert 'Welcome to CredentialMate' in result

    @pytest.mark.asyncio
    async def test_render_template_with_variables(self, template_service, sample_template_context):
        """
        Test rendering template with variable substitution

        Expected behavior:
        - Template service replaces {{ variable }} with context values
        - All variables in context are accessible
        - Missing variables raise UndefinedError (strict undefined)
        """
        template_content = """
        <h1>Hello, {{ first_name }} {{ last_name }}!</h1>
        <p>Your {{ license_type }} in {{ state }} expires in {{ days_remaining }} days.</p>
        """

        # Will FAIL: render_template() not implemented
        result = await template_service.render_template(
            template_name='test_variables.html',
            context=sample_template_context
        )

        assert 'Hello, John Doe!' in result
        assert 'Medical License' in result
        assert 'Texas' in result
        assert '30 days' in result

    @pytest.mark.asyncio
    async def test_render_template_with_loops(self, template_service):
        """
        Test rendering template with Jinja2 for loops

        Expected behavior:
        - Template service processes {% for %} loops correctly
        - Loop variables are scoped properly
        - Empty lists render nothing
        """
        context = {
            'licenses': [
                {'name': 'Medical License', 'state': 'TX'},
                {'name': 'DEA License', 'state': 'CA'},
                {'name': 'NP License', 'state': 'NY'}
            ]
        }

        # Will FAIL: loop processing not implemented
        result = await template_service.render_template(
            template_name='test_loops.html',
            context=context
        )

        assert 'Medical License' in result
        assert 'DEA License' in result
        assert 'NP License' in result
        assert result.count('<li>') == 3

    @pytest.mark.asyncio
    async def test_render_template_with_conditionals(self, template_service):
        """
        Test rendering template with Jinja2 if/else statements

        Expected behavior:
        - {% if %} conditions evaluate correctly
        - {% else %} blocks render when condition is false
        - Boolean logic (and, or, not) works
        """
        context = {
            'days_remaining': 7,
            'is_urgent': True,
            'user_type': 'premium'
        }

        # Will FAIL: conditional processing not implemented
        result = await template_service.render_template(
            template_name='test_conditionals.html',
            context=context
        )

        # Should show urgent message when days_remaining < 14
        assert 'URGENT' in result or 'urgent' in result


class TestTemplateErrorHandling:
    """
    Test error handling for template operations
    """

    @pytest.mark.asyncio
    async def test_template_not_found_error(self, template_service):
        """
        Test handling of missing template files

        Expected behavior:
        - Raises TemplateNotFound exception when template doesn't exist
        - Error message includes template name
        - Does not crash the application
        """
        # Will FAIL: error handling not implemented
        with pytest.raises(TemplateNotFound) as exc_info:
            await template_service.render_template(
                template_name='nonexistent_template.html',
                context={}
            )

        assert 'nonexistent_template.html' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_template_syntax_error(self, template_service):
        """
        Test handling of templates with invalid Jinja2 syntax

        Expected behavior:
        - Raises TemplateSyntaxError for malformed templates
        - Error message includes line number and description
        - Validation catches syntax errors before rendering
        """
        invalid_template = "{{ unclosed_variable"

        # Will FAIL: syntax error handling not implemented
        with pytest.raises(TemplateSyntaxError):
            # This should fail during template compilation
            await template_service.validate_template(invalid_template)

    @pytest.mark.asyncio
    async def test_template_missing_variable_error(self, template_service):
        """
        Test handling of undefined variables in templates

        Expected behavior:
        - Raises UndefinedError when required variable is missing
        - Error message includes variable name
        - StrictUndefined mode is enabled for security
        """
        context = {'first_name': 'John'}  # Missing 'last_name'

        template_content = "Hello, {{ first_name }} {{ last_name }}!"

        # Will FAIL: undefined variable detection not implemented
        with pytest.raises(UndefinedError) as exc_info:
            await template_service.render_template(
                template_name='test_undefined.html',
                context=context
            )

        assert 'last_name' in str(exc_info.value)


class TestTemplateSecurityAndSanitization:
    """
    Test security features of template rendering
    """

    @pytest.mark.asyncio
    async def test_template_xss_escaping(self, template_service):
        """
        Test auto-escaping of dangerous HTML/JavaScript

        Expected behavior:
        - Auto-escape enabled by default
        - <script> tags are escaped to &lt;script&gt;
        - Event handlers (onclick, onerror) are escaped
        - Prevents XSS attacks via template variables
        """
        malicious_context = {
            'user_input': '<script>alert("XSS")</script>',
            'onclick_payload': 'onclick="alert(\'XSS\')"'
        }

        # Will FAIL: auto-escaping not configured
        result = await template_service.render_template(
            template_name='test_xss.html',
            context=malicious_context
        )

        # Should NOT contain literal script tags
        assert '<script>' not in result
        assert '&lt;script&gt;' in result or '&amp;lt;script&amp;gt;' in result

        # Should escape event handlers
        assert 'onclick=' not in result


class TestTemplateInheritance:
    """
    Test Jinja2 template inheritance (extends, blocks)
    """

    @pytest.mark.asyncio
    async def test_template_inheritance(self, template_service):
        """
        Test template inheritance with base templates

        Expected behavior:
        - Child template extends base template
        - {% block %} sections are overridden correctly
        - Base template structure is preserved
        - Multiple levels of inheritance work
        """
        context = {'title': 'License Expiration Notice'}

        # Will FAIL: template inheritance not configured
        result = await template_service.render_template(
            template_name='license_expiration/30_days.html',
            context=context
        )

        # Should include base template elements
        assert 'CredentialMate' in result  # Brand from base template
        # Should include child template content
        assert 'License Expiration Notice' in result


class TestCustomFilters:
    """
    Test custom Jinja2 filters
    """

    @pytest.mark.asyncio
    async def test_date_format_filter(self, template_service):
        """
        Test custom date_format filter

        Expected behavior:
        - Formats ISO date strings to human-readable format
        - Default format: MM/DD/YYYY
        - Custom format parameter works
        - Handles datetime objects, date objects, and strings
        """
        context = {
            'expiration_date': '2025-12-31',
            'today': datetime.now()
        }

        # Will FAIL: date_format filter not implemented
        result = await template_service.render_template(
            template_name='test_date_filter.html',
            context=context
        )

        # Should format date (could be 12/31/2025 or December 31, 2025)
        assert '2025' in result
        assert '31' in result

    @pytest.mark.asyncio
    async def test_currency_filter(self, template_service):
        """
        Test custom currency filter

        Expected behavior:
        - Formats numbers as USD currency ($1,234.56)
        - Handles int, float, Decimal types
        - Includes dollar sign and comma separators
        - Rounds to 2 decimal places
        """
        context = {
            'renewal_fee': 250.00,
            'late_fee': 50.5,
            'total': Decimal('300.50')
        }

        # Will FAIL: currency filter not implemented
        result = await template_service.render_template(
            template_name='test_currency_filter.html',
            context=context
        )

        # Should format as currency
        assert '$250.00' in result
        assert '$50.50' in result
        assert '$300.50' in result

    @pytest.mark.asyncio
    async def test_phone_format_filter(self, template_service):
        """
        Test custom phone_format filter

        Expected behavior:
        - Formats 10-digit numbers as (XXX) XXX-XXXX
        - Handles strings and integers
        - Handles numbers with/without country code
        """
        context = {
            'support_phone': '5551234567',
            'emergency_phone': '18005551234'
        }

        # Will FAIL: phone_format filter not implemented
        result = await template_service.render_template(
            template_name='test_phone_filter.html',
            context=context
        )

        # Should format phone numbers
        assert '(555) 123-4567' in result or '555-123-4567' in result


class TestTemplateCaching:
    """
    Test template caching for performance
    """

    @pytest.mark.asyncio
    async def test_template_caching(self, template_service):
        """
        Test that templates are cached after first load

        Expected behavior:
        - First render loads template from file system
        - Subsequent renders use cached compiled template
        - Cache is memory-based (not file system)
        - Significantly faster on cache hit
        """
        context = {'name': 'Test'}

        # Will FAIL: caching not implemented
        # First render - should compile template
        result1 = await template_service.render_template(
            template_name='test_caching.html',
            context=context
        )

        # Second render - should use cache
        result2 = await template_service.render_template(
            template_name='test_caching.html',
            context=context
        )

        # Results should be identical
        assert result1 == result2

        # Verify cache was used (check internal cache store)
        # This is implementation-specific, but we can check if cache exists
        assert hasattr(template_service, '_cache') or hasattr(template_service, 'env')


class TestTemplatePreview:
    """
    Test template preview functionality for admin users
    """

    @pytest.mark.asyncio
    async def test_preview_mode_generation(self, template_service):
        """
        Test preview mode with auto-generated sample data

        Expected behavior:
        - Generates realistic sample data for all template variables
        - Returns both HTML and plain text versions
        - Sample data includes: names, dates, license types, states
        - Preview is safe (no real user data)
        """
        # Will FAIL: preview_template() not implemented
        html_result, text_result = await template_service.preview_template(
            template_id='license_expiration/30_days'
        )

        assert isinstance(html_result, str)
        assert isinstance(text_result, str)

        # Should contain sample data (realistic but fake)
        assert len(html_result) > 100  # Should be substantial HTML
        assert len(text_result) > 50   # Should have plain text version

        # Should NOT contain real user data
        assert 'SAMPLE' in html_result.upper() or 'PREVIEW' in html_result.upper()


class TestEmailTemplateRendering:
    """
    Test rendering complete email templates
    """

    @pytest.mark.asyncio
    async def test_render_email_template(self, template_service, sample_template_context):
        """
        Test rendering complete email template (HTML + text)

        Expected behavior:
        - Returns tuple of (html_body, text_body)
        - HTML version is fully rendered with styling
        - Text version is plain text (no HTML tags)
        - Both versions contain same core content
        """
        # Will FAIL: render_email_template() not implemented
        html_body, text_body = await template_service.render_email_template(
            template_id='license_expiration/30_days',
            context=sample_template_context
        )

        assert isinstance(html_body, str)
        assert isinstance(text_body, str)

        # HTML should have tags
        assert '<html>' in html_body or '<div>' in html_body

        # Text should not have tags
        assert '<html>' not in text_body
        assert '<div>' not in text_body

        # Both should contain key content
        assert 'Medical License' in html_body
        assert 'Medical License' in text_body
        assert '30' in html_body  # days_remaining
        assert '30' in text_body


# Run tests with: pytest tests/test_template_service.py -v
# Expected: ALL 12 tests FAIL (RED phase - implementation not yet done)
