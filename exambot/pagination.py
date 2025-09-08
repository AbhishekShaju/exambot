from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    """
    Custom pagination class to standardize pagination across the API.
    """
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class LargeResultsSetPagination(PageNumberPagination):
    """
    Custom pagination class for endpoints that may return larger result sets.
    """
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 200
