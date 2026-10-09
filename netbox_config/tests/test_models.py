"""
Test cases for NetBox Config Plugin models.
"""

from django.core.exceptions import ValidationError

from ..models import Config
from ..testing import PluginModelTestCase
from ..testing.utils import create_tags, create_test_device


class ConfigTestCase(PluginModelTestCase):
    """Test Config model."""

    @classmethod
    def setUpTestData(cls):
        """Set up test data for all tests."""
        cls.device = create_test_device()
        Config.objects.create(device=cls.device, config_format='yaml', config='a: 1')
        Config.objects.create(device=cls.device, config_format='json', config='{"a": 1}')
        Config.objects.create(device=cls.device, config_format='raw', config='a=1')

    def test_create_config(self):
        """Test creating a Config instance."""
        device = create_test_device()
        instance = Config.objects.create(device=device, config_format='yaml', config='a: 1')

        self.assertEqual(instance.device, device)
        self.assertEqual(instance.config_format, 'yaml')
        self.assertIsNotNone(instance.pk)

    def test_config_default_format(self):
        """Test that config_format defaults to 'raw'."""
        device = create_test_device()
        instance = Config.objects.create(device=device, config='some text')

        self.assertEqual(instance.config_format, 'raw')

    def test_config_str(self):
        """Test Config string representation."""
        instance = Config.objects.first()
        expected = f"{instance.device.name} ({instance.get_config_format_display()})"
        self.assertEqual(str(instance), expected)

    def test_config_absolute_url(self):
        """Test Config get_absolute_url method."""
        instance = Config.objects.first()
        url = instance.get_absolute_url()

        self.assertIsNotNone(url)
        self.assertIn(str(instance.pk), url)

    def test_config_unique_device_format(self):
        """Test that (device, config_format) must be unique."""
        with self.assertRaises(ValidationError):
            instance = Config(device=self.device, config_format='yaml', config='dup')
            instance.full_clean()

    def test_model_to_dict(self):
        """Test model_to_dict helper method."""
        instance = Config.objects.first()
        data = self.model_to_dict(instance)

        self.assertIn('device', data)
        self.assertEqual(data['device'], instance.device.pk)
        self.assertIn('id', data)

    def test_instance_equal(self):
        """Test assertInstanceEqual helper method."""
        instance = Config.objects.first()

        # Should pass with matching data
        self.assertInstanceEqual(
            instance,
            {'device': instance.device.pk, 'id': instance.pk}
        )

    def test_config_with_tags(self):
        """Test Config with tags."""
        tags = create_tags(['important', 'test'])
        instance = Config.objects.first()

        instance.tags.add(*tags)
        instance.save()

        self.assertEqual(instance.tags.count(), 2)
        self.assertIn(tags[0], instance.tags.all())

    def test_bulk_create(self):
        """Test bulk creation of Config instances."""
        initial_count = Config.objects.count()

        instances = [
            Config(device=create_test_device(), config_format='raw', config=f'Bulk {i}')
            for i in range(5)
        ]
        Config.objects.bulk_create(instances)

        self.assertEqual(
            Config.objects.count(),
            initial_count + 5
        )

    def test_query_filter(self):
        """Test filtering Config instances."""
        device = create_test_device()
        instance = Config.objects.create(device=device, config_format='yaml', config='filter: me')

        results = Config.objects.filter(device=device)
        self.assertEqual(results.count(), 1)
        self.assertEqual(results.first().pk, instance.pk)

    def test_ordering(self):
        """Test Config default ordering (by device, then config_format)."""
        instances = list(Config.objects.all())

        ordering_keys = [(instance.device_id, instance.config_format) for instance in instances]
        self.assertEqual(ordering_keys, sorted(ordering_keys))


class ConfigValidationTestCase(PluginModelTestCase):
    """Test Config validation."""

    def test_device_required(self):
        """Test that device is required."""
        with self.assertRaises(ValidationError):
            instance = Config(config_format='raw', config='no device')
            instance.full_clean()

    def test_invalid_config_format(self):
        """Test that config_format must be one of the defined choices."""
        device = create_test_device()

        with self.assertRaises(ValidationError):
            instance = Config(device=device, config_format='xml', config='<a/>')
            instance.full_clean()
