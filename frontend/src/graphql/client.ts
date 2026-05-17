import { ApolloClient, InMemoryCache, HttpLink, split } from '@apollo/client';
import { GraphQLWsLink } from '@apollo/client/link/subscriptions';
import { createClient } from 'graphql-ws';
import { getMainDefinition } from '@apollo/client/utilities';

/**
 * Apollo GraphQL Client Configuration Module.
 * 
 * Establishes a highly optimized split link network topology:
 * 1. Standard HTTP Link: Manages discrete, request-response Queries and Mutations.
 * 2. Reactive WebSocket Link: Maintains persistent TCP streams for real-time Subscriptions.
 * 
 * This enables sub-second vital sign updates to propagate from the edge directly 
 * to the visual dashboard widgets.
 */

// Establish standard HTTP Link target for Mutations and Queries
const httpLink = new HttpLink({
  uri: 'http://localhost:8080/graphql',
});

// Establish reactive WebSocket Link target for persistent Event Streams
const wsLink = new GraphQLWsLink(
  createClient({
    url: 'ws://localhost:8080/graphql',
    connectionParams: {
      reconnect: true, // Enables automatic reconnection in case of local network dropout
    },
  })
);

// Split link network router:
// Evaluates query definitions dynamically. If the operation is flagged as a 
// 'subscription', the traffic is routed over WebSockets (wsLink). Otherwise, 
// standard HTTP (httpLink) is utilized.
const splitLink = split(
  ({ query }) => {
    const definition = getMainDefinition(query);
    return (
      definition.kind === 'OperationDefinition' &&
      definition.operation === 'subscription'
    );
  },
  wsLink,
  httpLink
);

// Unified exported Apollo Client instance
export const client = new ApolloClient({
  link: splitLink,
  cache: new InMemoryCache(),
});