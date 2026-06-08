# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

"""`superset.ai_assistant` package.

Provides a tiny example AI assistant integration used for documentation
and local experimentation. This package is intentionally lightweight — it
should be safe to import in dev environments.
"""
from .agent import get_agent, set_agent
from .api import bp as blueprint


def load_app_settings(app=None):
	"""Lazily load settings loader from `settings.py`.

	This wrapper ensures importing `superset.ai_assistant` never fails
	if `settings` has transient import issues at startup.
	"""
	try:
		from .settings import load_app_settings as _loader

		return _loader(app)
	except Exception:
		return {}


__all__ = ["get_agent", "set_agent", "blueprint", "load_app_settings"]
