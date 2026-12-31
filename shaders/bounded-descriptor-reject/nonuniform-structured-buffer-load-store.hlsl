uint main(uint index : INDEX, uint element : ELEMENT) : SV_Target
{
    RWStructuredBuffer<uint> buffer = ResourceDescriptorHeap[NonUniformResourceIndex(index)];
    uint value = buffer[element];
    buffer[element] = value + 1u;
    return value;
}
