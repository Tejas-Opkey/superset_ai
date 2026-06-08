/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *   http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied.  See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */
import { SupersetClient } from '@superset-ui/core';
import { useCallback, useRef } from 'react';

export type ChatHistoryMessage = {
  role: 'user' | 'assistant';
  content: string;
};

// Keep backward compatibility with the previous signature (userMessage only),
// while allowing callers to pass an explicit chat history.
export type SendMessageFn = (
  userMessage: string,
  history?: ChatHistoryMessage[],
) => Promise<string>;

interface UseChatBotOptions {
  sendMessage?: SendMessageFn;
}

// The backend can do multiple network hops (LLM + MCP tools).
// Keep this comfortably above typical 95p latency.
const QUERY_TIMEOUT_MS = 120000;

// Default implementation: call the backend `/ai-assistant/query` endpoint.
// SupersetClient attaches the CSRF token required by Flask-WTF.
const defaultSendMessage: SendMessageFn = async (userMessage: string) => {
  try {
    const { json } = await SupersetClient.post({
      endpoint: '/ai-assistant/query',
      jsonPayload: {
        prompt: userMessage,
        timeout: Math.ceil(QUERY_TIMEOUT_MS / 1000),
      },
      timeout: QUERY_TIMEOUT_MS,
    });

    const data = json as { result?: string; error?: string };

    if (data?.result) return String(data.result);

    throw new Error(data?.error || 'Unexpected response from AI assistant');
  } catch (err) {
    const message = (err as Error)?.message ?? '';
    if (message.toLowerCase().includes('timeout')) {
      throw new Error('AI assistant request timed out');
    }
    throw err;
  }
};

const sendMessageWithHistory: SendMessageFn = async (
  userMessage: string,
  history?: ChatHistoryMessage[],
) => {
  // If no history was provided, fall back to the old API contract.
  if (!history || history.length === 0) {
    return defaultSendMessage(userMessage);
  }

  try {
    const { json } = await SupersetClient.post({
      endpoint: '/ai-assistant/query',
      jsonPayload: {
        // Keep `prompt` for backward compatibility / debugging.
        prompt: userMessage,
        messages: history,
        timeout: Math.ceil(QUERY_TIMEOUT_MS / 1000),
      },
      timeout: QUERY_TIMEOUT_MS,
    });

    const data = json as { result?: string; error?: string };
    if (data?.result) return String(data.result);
    throw new Error(data?.error || 'Unexpected response from AI assistant');
  } catch (err) {
    const message = (err as Error)?.message ?? '';
    if (message.toLowerCase().includes('timeout')) {
      throw new Error('AI assistant request timed out');
    }
    throw err;
  }
};

export function useChatBot(options: UseChatBotOptions = {}) {
  const sendMessageRef = useRef<SendMessageFn>(
    options.sendMessage || sendMessageWithHistory,
  );

  // Update the ref if sendMessage changes
  sendMessageRef.current = options.sendMessage || sendMessageWithHistory;

  const sendMessage = useCallback<SendMessageFn>(
    async (userMessage: string, history?: ChatHistoryMessage[]) =>
      sendMessageRef.current(userMessage, history),
    [],
  );

  return { sendMessage };
}
