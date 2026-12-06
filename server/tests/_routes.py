# ========= Copyright 2025-2026 @ Eigent.ai All Rights Reserved. =========
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ========= Copyright 2025-2026 @ Eigent.ai All Rights Reserved. =========
"""Route introspection that works before and after FastAPI 0.163."""

from fastapi.routing import APIRoute


def flat_api_routes(routes) -> list[APIRoute]:
    """Return the APIRoutes behind `routes`, including those of included routers.

    FastAPI 0.163 keeps an included router as one `_IncludedRouter` entry instead of
    copying its routes. The original route keeps its own path, which equals the served
    path here because the tests include routers without a prefix.
    """
    try:
        from fastapi.routing import iter_route_contexts
    except ImportError:  # FastAPI < 0.163 copies included routes into `routes`
        return [route for route in routes if isinstance(route, APIRoute)]
    return [
        context.original_route
        for context in iter_route_contexts(routes)
        if isinstance(context.original_route, APIRoute)
    ]
