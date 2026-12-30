uint main(uint index : INDEX) : SV_Target
{
    RWStructuredBuffer<uint> buffer = ResourceDescriptorHeap[NonUniformResourceIndex(index)];
    uint previous_value;
    InterlockedAdd(buffer[0], 1u, previous_value);
    uint incremented_counter = buffer.IncrementCounter();
    uint decremented_counter = buffer.DecrementCounter();
    return previous_value + incremented_counter + decremented_counter;
}
