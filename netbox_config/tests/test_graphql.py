"""
Test cases for NetBox Config Plugin GraphQL API.
"""
from ..models import Config
from ..testing import PluginGraphQLTestCase
from ..testing.utils import create_test_device


class ConfigGraphQLTestCase(PluginGraphQLTestCase):
    """Test Config GraphQL queries."""

    @classmethod
    def setUpTestData(cls):
        """Set up test data for all tests."""
        cls.device = create_test_device()
        Config.objects.create(device=cls.device, config_format='yaml', config='a: 1')
        Config.objects.create(device=cls.device, config_format='json', config='{"a": 1}')
        Config.objects.create(device=cls.device, config_format='raw', config='a=1')

    def test_query_config(self):
        """Test GraphQL query for a single Config."""
        self.add_permissions('netbox_config.view_config')

        instance = Config.objects.first()

        query = (
            "query { "
            "config(id: " + str(instance.pk) + ") { "
            "id config_format config "
            "} "
            "}"
        )

        response = self.execute_query(query)
        self.assertIsNone(response.get('errors'))

        data = response['data']['config']
        self.assertEqual(data['id'], str(instance.pk))
        # strawberry_django represents a `choices` CharField as a GraphQL enum;
        # assert loosely since the exact member casing isn't part of our contract.
        self.assertEqual(data['config_format'].lower(), instance.config_format.lower())
        self.assertEqual(data['config'], instance.config)

    def test_query_config_list(self):
        """Test GraphQL query for list of Configs."""
        self.add_permissions('netbox_config.view_config')

        query = """
        query {
            config_list {
                id
                config_format
            }
        }
        """

        response = self.execute_query(query)
        self.assertIsNone(response.get('errors'))

        data = response['data']['config_list']
        self.assertEqual(len(data), 3)
        self.assertIn('id', data[0])
        self.assertIn('config_format', data[0])

    def test_query_config_with_all_fields(self):
        """Test GraphQL query with all available fields."""
        self.add_permissions('netbox_config.view_config')

        instance = Config.objects.first()

        query = (
            "query { "
            "config(id: " + str(instance.pk) + ") { "
            "id config_format config created last_updated "
            "device { id } "
            "} "
            "}"
        )

        response = self.execute_query(query)
        self.assertIsNone(response.get('errors'))

        data = response['data']['config']
        self.assertEqual(data['id'], str(instance.pk))
        self.assertEqual(data['config'], instance.config)
        self.assertEqual(data['device']['id'], str(instance.device_id))
        self.assertIsNotNone(data['created'])
        self.assertIsNotNone(data['last_updated'])
