"""
Test cases for NetBox Config Plugin views.
"""

from django.urls import reverse

from ..models import Config
from ..testing import PluginViewTestCase
from ..testing.utils import create_test_device, disable_warnings


class ConfigViewTestCase(PluginViewTestCase):
    """Test Config views."""

    @classmethod
    def setUpTestData(cls):
        """Set up test data for all tests."""
        cls.device = create_test_device()
        Config.objects.create(device=cls.device, config_format='yaml', config='a: 1')
        Config.objects.create(device=cls.device, config_format='json', config='{"a": 1}')
        Config.objects.create(device=cls.device, config_format='raw', config='a=1')

    def setUp(self):
        """Set up each test."""
        super().setUp()
        self.base_url = 'plugins:netbox_config:config'

    def test_list_configs(self):
        """Test Config list view."""
        self.add_permissions('netbox_config.view_config')

        url = reverse('plugins:netbox_config:config_list')
        response = self.client.get(url)

        self.assertHttpStatus(response, 200)

    def test_list_configs_without_permission(self):
        """Test Config list view without permission."""
        url = reverse('plugins:netbox_config:config_list')

        with disable_warnings('django.request'):
            response = self.client.get(url)
            self.assertHttpStatus(response, 403)

    def test_view_config(self):
        """Test Config detail view."""
        self.add_permissions('netbox_config.view_config')

        instance = Config.objects.first()
        url = reverse('plugins:netbox_config:config', kwargs={'pk': instance.pk})
        response = self.client.get(url)

        self.assertHttpStatus(response, 200)
        self.assertEqual(response.context['object'], instance)

    def test_create_config(self):
        """Test creating a Config via form."""
        self.add_permissions(
            'netbox_config.add_config',
            'netbox_config.view_config'
        )

        url = reverse('plugins:netbox_config:config_add')
        device = create_test_device()

        form_data = self.post_data({
            'device': device,
            'config_format': 'yaml',
            'config': 'created: true',
        })

        response = self.client.post(url, form_data, follow=True)
        self.assertHttpStatus(response, 200)

        # Verify object was created
        instance = Config.objects.get(device=device, config_format='yaml')
        self.assertEqual(instance.config, 'created: true')

    def test_create_config_without_permission(self):
        """Test creating a Config without permission."""
        url = reverse('plugins:netbox_config:config_add')

        with disable_warnings('django.request'):
            response = self.client.get(url)
            self.assertHttpStatus(response, 403)

    def test_edit_config(self):
        """Test editing a Config via form."""
        self.add_permissions(
            'netbox_config.change_config',
            'netbox_config.view_config'
        )

        instance = Config.objects.first()
        url = reverse('plugins:netbox_config:config_edit', kwargs={'pk': instance.pk})

        new_config = 'edited: true'
        form_data = self.post_data({
            'device': instance.device,
            'config_format': instance.config_format,
            'config': new_config,
        })

        response = self.client.post(url, form_data, follow=True)
        self.assertHttpStatus(response, 200)

        # Verify object was updated
        instance.refresh_from_db()
        self.assertEqual(instance.config, new_config)

    def test_delete_config(self):
        """Test deleting a Config."""
        self.add_permissions(
            'netbox_config.delete_config',
            'netbox_config.view_config'
        )

        instance = Config.objects.first()
        url = reverse('plugins:netbox_config:config_delete', kwargs={'pk': instance.pk})

        # Confirm deletion
        response = self.client.post(url, {'confirm': True}, follow=True)
        self.assertHttpStatus(response, 200)

        # Verify object was deleted
        self.assertFalse(
            Config.objects.filter(pk=instance.pk).exists()
        )

    def test_delete_config_without_permission(self):
        """Test deleting a Config without permission."""
        instance = Config.objects.first()
        url = reverse('plugins:netbox_config:config_delete', kwargs={'pk': instance.pk})

        with disable_warnings('django.request'):
            response = self.client.get(url)
            self.assertHttpStatus(response, 403)


class ConfigFormTestCase(PluginViewTestCase):
    """Test Config form validation."""

    def setUp(self):
        """Set up each test."""
        super().setUp()
        self.add_permissions(
            'netbox_config.add_config',
            'netbox_config.view_config'
        )

    def test_form_validation_missing_device(self):
        """Test form validation with a missing device."""
        url = reverse('plugins:netbox_config:config_add')
        form_data = self.post_data({'config_format': 'raw', 'config': 'no device'})

        response = self.client.post(url, form_data)
        self.assertHttpStatus(response, 200)  # Form redisplay

        # Should not create object
        self.assertEqual(Config.objects.filter(config='no device').count(), 0)

    def test_form_validation_duplicate_device_format(self):
        """Test form validation with a duplicate (device, config_format) pair."""
        device = create_test_device()
        Config.objects.create(device=device, config_format='yaml', config='a: 1')

        url = reverse('plugins:netbox_config:config_add')
        form_data = self.post_data({
            'device': device,
            'config_format': 'yaml',
            'config': 'a: 2',
        })

        response = self.client.post(url, form_data)
        self.assertHttpStatus(response, 200)  # Form redisplay

        # Should only have one instance for this device/format pair
        self.assertEqual(
            Config.objects.filter(device=device, config_format='yaml').count(),
            1
        )
