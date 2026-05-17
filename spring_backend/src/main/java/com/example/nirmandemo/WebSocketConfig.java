package com.example.nirmandemo;


import org.springframework.context.annotation.Configuration;
import org.springframework.messaging.simp.config.MessageBrokerRegistry;
import org.springframework.web.socket.config.annotation.EnableWebSocketMessageBroker;
import org.springframework.web.socket.config.annotation.StompEndpointRegistry;
import org.springframework.web.socket.config.annotation.WebSocketMessageBrokerConfigurer;

/**
 * Enterprise STOMP WebSocket Message Broker Configuration.
 * 
 * Registers WebSocket endpoints, activates SockJS fallback layers,
 * and configures standard in-memory message brokers to facilitate
 * real-time, low-latency client-server notifications.
 *
 * @author Safe-T Engineering Team
 */
@Configuration
@EnableWebSocketMessageBroker
public class WebSocketConfig implements WebSocketMessageBrokerConfigurer {

    /**
     * Configures the internal simple message broker.
     * Sets "/topic" as the prefix for message routing from server to clients,
     * and "/app" as the destination prefix for messages traveling from client to server.
     *
     * @param config The registry configuration builder.
     */
    @Override
    public void configureMessageBroker(MessageBrokerRegistry config) {
        config.enableSimpleBroker("/topic");
        config.setApplicationDestinationPrefixes("/app");
    }

    /**
     * Registers active STOMP endpoints on the HTTP server context.
     * Registers the endpoint "/ws" with cross-origin wildcards to allow 
     * local Vite development servers (running on port 5173) to connect successfully.
     *
     * @param registry The STOMP endpoint registry builder.
     */
    @Override
    public void registerStompEndpoints(StompEndpointRegistry registry) {
        registry.addEndpoint("/ws").setAllowedOrigins("*");
    }
}
