"""
Test cases for NetBox Config Plugin REST API.
"""
from ..models import Config
from ..testing import PluginAPITestCase
from ..testing.utils import create_test_device, disable_warnings


class ConfigAPITestCase(PluginAPITestCase):
    """Test Config API endpoints."""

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
        self.list_url_name = 'plugins-api:netbox_config-api:config-list'
        self.detail_url_name = 'plugins-api:netbox_config-api:config-detail'

    def test_list_configs(self):
        """Test GET request to list Configs."""
        self.add_permissions('netbox_config.view_config')

        url = self._get_list_url()
        response = self.client.get(url)

        self.assertHttpStatus(response, 200)
        self.assertEqual(response.data['count'], 3)
        self.assertIn('results', response.data)

    def test_list_configs_without_permission(self):
        """Test GET request without permission."""
        url = self._get_list_url()

        with disable_warnings('django.request'):
            response = self.client.get(url)
            self.assertHttpStatus(response, 403)

    def test_get_config(self):
        """Test GET request for a single Config."""
        self.add_permissions('netbox_config.view_config')

        instance = Config.objects.first()
        url = self._get_detail_url(instance)
        response = self.client.get(url)

        self.assertHttpStatus(response, 200)
        self.assertEqual(response.data['id'], instance.pk)
        self.assertEqual(response.data['device'], instance.device.pk)
        self.assertEqual(response.data['config_format'], instance.config_format)

    def test_create_config(self):
        """Test POST request to create a Config."""
        self.add_permissions('netbox_config.add_config')

        url = self._get_list_url()
        device = create_test_device()

        data = {
            'device': device.pk,
            'config_format': 'yaml',
            'config': 'created: true',
        }

        response = self.client.post(url, data, format='json')
        self.assertHttpStatus(response, 201)

        # Verify object was created
        instance = Config.objects.get(device=device, config_format='yaml')
        self.assertEqual(instance.config, 'created: true')
        self.assertEqual(response.data['id'], instance.pk)

    def test_create_config_without_permission(self):
        """Test POST request without permission."""
        url = self._get_list_url()
        device = create_test_device()

        with disable_warnings('django.request'):
            data = {'device': device.pk, 'config_format': 'raw', 'config': 'Test'}
            response = self.client.post(url, data, format='json')
            self.assertHttpStatus(response, 403)

    def test_bulk_create_configs(self):
        """Test bulk creation via API."""
        self.add_permissions('netbox_config.add_config')

        url = self._get_list_url()
        data = [
            {'device': create_test_device().pk, 'config_format': 'raw', 'config': f'Bulk {i}'}
            for i in range(1, 4)
        ]

        response = self.client.post(url, data, format='json')
        self.assertHttpStatus(response, 201)
        self.assertEqual(len(response.data), 3)

        # Verify objects were created
        for item in data:
            self.assertTrue(
                Config.objects.filter(device=item['device'], config=item['config']).exists()
            )

    def test_update_config(self):
        """Test PATCH request to update a Config."""
        self.add_permissions('netbox_config.change_config')

        instance = Config.objects.first()
        url = self._get_detail_url(instance)
        new_config = 'updated: true'

        data = {'config': new_config}

        response = self.client.patch(url, data, format='json')
        self.assertHttpStatus(response, 200)

        # Verify object was updated
        instance.refresh_from_db()
        self.assertEqual(instance.config, new_config)

    def test_update_config_without_permission(self):
        """Test PATCH request without permission."""
        instance = Config.objects.first()
        url = self._get_detail_url(instance)

        with disable_warnings('django.request'):
            response = self.client.patch(url, {'config': 'Test'}, format='json')
            self.assertHttpStatus(response, 403)

    def test_delete_config(self):
        """Test DELETE request to remove a Config."""
        self.add_permissions('netbox_config.delete_config')

        instance = Config.objects.first()
        url = self._get_detail_url(instance)

        response = self.client.delete(url)
        self.assertHttpStatus(response, 204)

        # Verify object was deleted
        self.assertFalse(
            Config.objects.filter(pk=instance.pk).exists()
        )

    def test_delete_config_without_permission(self):
        """Test DELETE request without permission."""
        instance = Config.objects.first()
        url = self._get_detail_url(instance)

        with disable_warnings('django.request'):
            response = self.client.delete(url)
            self.assertHttpStatus(response, 403)

    def test_options_config(self):
        """Test OPTIONS request for list endpoint."""
        self.add_permissions('netbox_config.view_config')

        url = self._get_list_url()
        response = self.client.options(url)

        self.assertHttpStatus(response, 200)


class ConfigAPIValidationTestCase(PluginAPITestCase):
    """Test Config API validation."""

    def setUp(self):
        """Set up each test."""
        super().setUp()
        self.add_permissions('netbox_config.add_config')
        self.list_url_name = 'plugins-api:netbox_config-api:config-list'

    def test_create_without_device(self):
        """Test that the API validates a missing device."""
        url = self._get_list_url()
        data = {'config_format': 'raw', 'config': 'no device'}

        response = self.client.post(url, data, format='json')
        self.assertHttpStatus(response, 400)
        self.assertIn('device', response.data)

    def test_create_with_duplicate_device_format(self):
        """Test that the API validates duplicate (device, config_format) pairs."""
        device = create_test_device()
        Config.objects.create(device=device, config_format='yaml', config='a: 1')

        url = self._get_list_url()
        data = {'device': device.pk, 'config_format': 'yaml', 'config': 'a: 2'}

        response = self.client.post(url, data, format='json')
        self.assertHttpStatus(response, 400)

    def test_create_with_missing_required_field(self):
        """Test that the API validates required fields."""
        url = self._get_list_url()
        data = {}  # Missing device and config

        response = self.client.post(url, data, format='json')
        self.assertHttpStatus(response, 400)
        self.assertIn('device', response.data)
        self.assertIn('config', response.data)
