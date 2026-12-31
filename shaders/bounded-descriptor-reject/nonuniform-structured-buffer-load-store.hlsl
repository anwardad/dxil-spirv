uint main(uint index : INDEX, uint element : ELEMENT) : SV_Target
{
    StructuredBuffer<uint> source = ResourceDescriptorHeap[NonUniformResourceIndex(index)];
    RWStructuredBuffer<uint> destination = ResourceDescriptorHeap[NonUniformResourceIndex(index + 1)];
    uint value = source[element];
    destination[element] = value + 1u;
    return value;
}
