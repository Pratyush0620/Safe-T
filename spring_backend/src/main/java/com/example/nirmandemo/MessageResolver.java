package com.example.nirmandemo;


import com.example.nirmandemo.entities.FactoryData;
import com.example.nirmandemo.entities.Vitals;
import com.example.nirmandemo.services.VitalService;
import org.springframework.graphql.data.method.annotation.Argument;
import org.springframework.graphql.data.method.annotation.MutationMapping;
import org.springframework.graphql.data.method.annotation.SubscriptionMapping;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import org.springframework.stereotype.Controller;
import reactor.core.publisher.Flux;

/**
 * GraphQL Controller and Subscription Message Resolver.
 * 
 * Maps incoming GraphQL Mutations (used by Python Edge AI Gateway to push data)
 * and resolves reactive Subscription Mappings (used by Web Clients to stream updates).
 *
 * @author Safe-T Engineering Team
 */
@Controller
public class MessageResolver {

    /**
     * Service layer that handles thread-safe reactive Flux publisher sinks.
     */
    private final VitalService messageService;

    /**
     * Stomp / SockJS WebSocket messaging template wrapper.
     */
    private final SimpMessagingTemplate messagingTemplate;

    /**
     * Dependency injection constructor.
     *
     * @param messageService    The {@link VitalService} reactive sink service context.
     * @param messagingTemplate The STOMP message-sending helper.
     */
    public MessageResolver(VitalService messageService, SimpMessagingTemplate messagingTemplate) {
        this.messageService = messageService;
        this.messagingTemplate = messagingTemplate;
    }

    /**
     * GraphQL Mutation Mapping: Pushes fresh worker vital signs into the subscription flow.
     * Maps the incoming arguments to a new {@link Vitals} entity and pushes to reactive sinks.
     *
     * @param topic      The specific target band identifier (e.g. 'band1').
     * @param heartRate  The worker heartbeat BPM.
     * @param spo2       The worker blood oxygen levels percentage.
     * @param bodyTemp   The worker core body temperature in Celsius.
     * @param ledStatus  The safety risk classification level.
     * @param sos        The manual panic button touch status.
     * @param isActive   Worker active monitoring flag.
     * @return The constructed {@link Vitals} message object.
     */
    @MutationMapping
    public Vitals sendVitals(
            @Argument String topic,
            @Argument Integer heartRate,
            @Argument Integer spo2,
            @Argument Float bodyTemp,
            @Argument Integer ledStatus,
            @Argument Boolean sos,
            @Argument Boolean isActive
    ) {
        Vitals newMessage = Vitals.builder()
                .topic(topic)
                .heartRate(heartRate)
                .spo2(spo2)
                .bodyTemp(bodyTemp)
                .ledStatus(ledStatus)
                .sos(sos)
                .isActive(true)
                .build();
        messageService.addSink(newMessage);
        messagingTemplate.convertAndSend("/topic/" + topic, newMessage);
        return newMessage;
    }

    /**
     * GraphQL Mutation Mapping: Pushes factory environmental measurements into the subscription flow.
     *
     * @param topic       The specific target sensor identifier (e.g. 'factory').
     * @param temperature Factory surrounding temperature.
     * @param humidity    Factory surrounding humidity.
     * @param aqiScore    Air Quality Index score.
     * @param co2Ppm      Carbon Dioxide concentration in PPM.
     * @param benzenePpm  Benzene chemical concentration in PPM.
     * @param ammoniaPpm  Ammonia chemical concentration in PPM.
     * @param alcoholPpm  Gaseous alcohol concentration in PPM.
     * @return The constructed {@link FactoryData} message object.
     */
    @MutationMapping
    public FactoryData sendFactoryData(
            @Argument String topic,
            @Argument double temperature,
            @Argument double humidity,
            @Argument Integer aqiScore,
            @Argument double co2Ppm,
            @Argument double benzenePpm,
            @Argument double ammoniaPpm,
            @Argument double alcoholPpm
            ) {
        FactoryData newMessage = FactoryData.builder()
                .topic(topic)
                .temperature(temperature)
                .humidity(humidity)
                .aqiScore(aqiScore)
                .co2Ppm(co2Ppm)
                .benzenePpm(benzenePpm)
                .ammoniaPpm(ammoniaPpm)
                .alcoholPpm(alcoholPpm)
                .build();
        messageService.addFactoryDataSink(newMessage);
        messagingTemplate.convertAndSend("/topic/" + topic, newMessage);
        return newMessage;
    }

    /**
     * GraphQL Subscription Mapping: Serves a continuous, reactive stream of worker vitals
     * directly to subscribed front-end web clients over WebSocket connections.
     *
     * @param topic The target band topic to subscribe to.
     * @return A reactive {@link Flux} of {@link Vitals} messages.
     */
    @SubscriptionMapping
    public Flux<Vitals> vitalUpdates(@Argument String topic) {
        return messageService.messageStream(topic);
    }

    /**
     * GraphQL Subscription Mapping: Serves a continuous, reactive stream of environmental
     * factory parameters directly to subscribed front-end web clients over WebSockets.
     *
     * @param topic The target factory topic to subscribe to.
     * @return A reactive {@link Flux} of {@link FactoryData} messages.
     */
    @SubscriptionMapping
    public Flux<FactoryData> factoryDataUpdates(@Argument String topic) {
        return messageService.factoryDataStream(topic);
    }
}
